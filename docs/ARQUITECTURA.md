# Arquitectura

## Capas

```
Petición → urls → vista (permisos + formulario) → services (escriben, con transacción)
                                               → selectors (leen, optimizados)
                                               → plantilla (HTML + Bootstrap)
```

- **Vistas** (`core/views/`, `gestion/views.py`, `cuentas/views.py`): delgadas. Comprueban el rol,
  validan el formulario, llaman a un servicio o selector y renderizan. No contienen reglas de negocio.
- **Servicios** (`core/services/`, `gestion/services.py`): toda operación que modifica datos.
  Usan `transaction.atomic()` y lanzan `ReglaNegocio` con un mensaje para el usuario.
- **Selectores** (`core/selectors.py`): consultas de solo lectura con `annotate`, `select_related`
  y agregaciones en una pasada (sin N+1).
- **Formularios** (`*/forms.py`): validación de entrada; `BootstrapMixin` aplica estilos.
- **Roles** (`cuentas/roles.py`): fuente única de qué rol ve qué módulo (`ROLES`) y el decorador
  `@vista_permitida("modulo")`.

## Carpetas

```
config/                 settings (todo por variables de entorno / .env), urls, wsgi
cuentas/                autenticación y acceso
  roles.py              ROLES, PRIORIDAD, vista_permitida, rol_de
  seguridad.py          IP real tras proxy, bloqueo por intentos fallidos
  google.py             política de Google (función pura, probada)
  adapters.py           adaptadores de django-allauth (sin registro público)
  models.py             IntentoAcceso (auditoría + bloqueo)
  views.py, urls.py     login, salir (POST), mi cuenta, recuperar contraseña
gestion/                panel autogestionable /gestion/
  models.py             Configuracion (registro único pk=1)
  conf.py               obtener_config(request): 1 consulta por petición
  context_processors.py inyecta marca y paleta de colores en todas las páginas
  services.py           usuarios: crear, rol, activar, clave — nunca sin admin activo
core/                   negocio del centro
  models.py             Categoria, TipoSolicitud, Taller, Participante, Inscripcion, Asistencia, Solicitud
  services/             inscripciones, asistencia, atencion, participantes, talleres
  selectors.py          panel, búsquedas, historial, resumen de asistencia, reportes
  exports.py            CSV seguro (anti inyección de fórmulas)
  views/                un módulo por pantalla
  static/core/          styles.css (variables, tema claro/oscuro), js/app.js (sin JS en línea)
templates/              403, 404, 500 y pantallas de allauth sobrescritas
```

## Modelo de datos

- `Categoria(nombre, color, activa, orden)` y `TipoSolicitud(nombre, requiere_taller, libera_cupo, activo, orden)`:
  catálogos editables. Protegidos con `PROTECT`: si están en uso solo se desactivan.
- `Taller(nombre, categoria→, profesor, horario, capacidad, estado, docente→User)`.
  Estado visible: **abierto/lleno** se calculan con los inscritos; **cancelado/finalizado** se guardan.
- `Participante(…, activo)`: la baja es lógica (conserva historial).
- `Inscripcion(participante, taller, fecha, registrada_por)` — única por (participante, taller).
- `Asistencia(taller, participante, fecha, presente, registrada_por)` — única por (taller, participante, fecha).
- `Solicitud(participante, tipo→, taller, detalle, atendida, atendida_por, fecha_atencion)`.
- `Configuracion` (gestion) e `IntentoAcceso` (cuentas).

Las migraciones `core/0003–0005` convierten los antiguos textos de categoría y tipo en claves foráneas
sin perder datos (crear catálogos → poblar → reemplazar columnas).

## Reglas críticas

| Regla | Dónde |
|---|---|
| Sin sobreventa ni duplicados: el taller se bloquea (`select_for_update`; en SQLite, transacciones `IMMEDIATE`) y los cupos se cuentan dentro de la transacción; restricción única en BD | `services/inscripciones.py`, `settings.DATABASES` |
| No inscribir en talleres cancelados/finalizados, participantes de baja, ni pasar el máximo por participante | `services/inscripciones.py` |
| Capacidad nunca menor que los inscritos; no borrar talleres con inscritos | `forms.TallerForm`, `services/talleres.py` |
| Atender una solicitud que "libera cupo" retira la inscripción en la misma transacción y registra quién/cuándo | `services/atencion.py` |
| Asistencia: sin fechas futuras; fechas inválidas se corrigen con aviso; solo alumnos del taller | `services/asistencia.py` |
| Profesor: solo sus talleres asignados | `selectors.talleres_visibles` |
| Siempre queda al menos un administrador activo; nadie se quita a sí mismo el acceso | `gestion/services.py` |
| Bloqueo de fuerza bruta por usuario+IP y por IP; IP de `X-Forwarded-For` solo tras proxy confiable | `cuentas/seguridad.py` |
| CSV: celdas que empiezan por `= + - @` o caracteres de control se neutralizan con `'` | `core/exports.py` |
| Salir solo por POST con CSRF; cookies seguras, HSTS y cabeceras en producción | `cuentas/urls.py`, `settings` |
