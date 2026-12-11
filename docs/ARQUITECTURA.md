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
  services/             inscripciones, asistencia, atencion, participantes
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
- `Inscripcion(participante, taller, fecha, estado, registrada_por, cancelada_en, cancelada_por)` —
  puede haber varias históricas, pero solo una activa por participante y taller.
- `Asistencia(taller, participante, fecha, presente, registrada_por)` — única por (taller, participante, fecha).
- `Solicitud(participante, tipo→, taller, detalle, atendida, atendida_por, fecha_atencion)`.
- `Configuracion` (gestion) e `IntentoAcceso` (cuentas).

Las migraciones `core/0003–0005` convierten los antiguos textos de categoría y tipo en claves foráneas
sin perder datos. `core/0006` añade el estado y la auditoría de cancelación, y protege los registros
históricos de borrados en cascada.

## Acceso por rol

La portada pública está en `/`; el acceso del personal está en `/login/` y, tras
autenticarse, el usuario llega a su panel en `/panel/`. La cabecera pública no se
comparte con el login ni con los módulos internos.

| Rol | Módulos y acciones |
|---|---|
| Recepción | Consulta talleres/cupos y registra/consulta participantes e inscripciones. |
| Profesor | Consulta sus talleres y padrones (sin datos de contacto ni acciones de matrícula), valida las listas y registra asistencia. |
| Coordinación | Define y organiza los talleres, horarios y criterios de organización. |
| Administración | Consulta los reportes de talleres, cupos y participación; no gestiona talleres ni matrículas. |

El panel no concede a estos roles funciones que el Caso 06 no les asigna: Atención,
consulta general de profesores y Gestión no aparecen en sus menús ni aceptan acceso directo.

## Reglas críticas

| Regla | Dónde |
|---|---|
| Sin sobreventa ni duplicados: el taller se bloquea (`select_for_update`; en SQLite, transacciones `IMMEDIATE`) y los cupos se cuentan dentro de la transacción; restricción única en BD | `services/inscripciones.py`, `settings.DATABASES` |
| No inscribir en talleres cancelados/finalizados, participantes de baja, ni pasar el máximo por participante | `services/inscripciones.py` |
| Capacidad nunca menor que las inscripciones activas; los talleres se finalizan/cancelan y no se borran | `forms.TallerForm`, `models.py` |
| Cancelar inscripción libera cupo, registra quién/cuándo y conserva el historial; solo las activas consumen cupo | `services/inscripciones.py` |
| No se permite borrado de participantes, talleres, inscripciones, asistencias o solicitudes desde los paneles | `core/urls.py`, `core/admin.py`, `models.py` |
| Asistencia: sin fechas futuras; fechas inválidas se corrigen con aviso; solo alumnos del taller | `services/asistencia.py` |
| Profesor: solo sus talleres/padrones asignados; solo Recepción puede gestionar matrículas | `selectors.talleres_visibles`, `views/inscripciones.py` |
| Bloqueo de fuerza bruta por usuario+IP y por IP; IP de `X-Forwarded-For` solo tras proxy confiable | `cuentas/seguridad.py` |
| CSV: celdas que empiezan por `= + - @` o caracteres de control se neutralizan con `'` | `core/exports.py` |
| Salir solo por POST con CSRF; cookies seguras, HSTS y cabeceras en producción | `cuentas/urls.py`, `settings` |
