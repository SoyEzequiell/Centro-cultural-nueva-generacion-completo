# Centro Cultural Nueva Generación

Sistema de gestión para un centro cultural: talleres, participantes, inscripciones,
asistencia, atención de solicitudes y reportes. Hecho con Django, con roles de acceso,
panel de administración propio e inicio de sesión opcional con Google.

## Estructura

```
config/      Ajustes (por variables de entorno), urls, wsgi/asgi
cuentas/     Autenticación, roles, recuperación de contraseña, Google OAuth
gestion/     Panel autogestionable (/gestion/): marca, usuarios, catálogos, reglas
core/        Negocio del centro: talleres, participantes, inscripciones, asistencia
templates/   Plantillas globales (403/404/500, allauth)
docs/        ARQUITECTURA.md, DESPLIEGUE.md, GOOGLE_OAUTH.md
```

## Puesta en marcha local

```bash
# 1. Crear y activar el entorno virtual
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configuración (opcional en local)
cp .env.example .env              # Windows: copy .env.example .env

# 4. Base de datos, roles y administrador inicial
python manage.py migrate
ADMIN_USER=admin ADMIN_PASSWORD=cambia-esto python manage.py inicializar
# Windows (PowerShell): $env:ADMIN_USER="admin"; $env:ADMIN_PASSWORD="cambia-esto"; python manage.py inicializar

# 5. (Opcional) Datos de demostración
python manage.py cargar_demo

# 6. Ejecutar
python manage.py runserver
```

Pruebas: `python manage.py test`

## Documentación

- [Arquitectura](docs/ARQUITECTURA.md)
- [Despliegue](docs/DESPLIEGUE.md)
- [Google OAuth](docs/GOOGLE_OAUTH.md)

## Seguridad

Nunca subas `.env`, `db.sqlite3` ni `media/` al repositorio (ya están en `.gitignore`).
En producción define `DEBUG=0` y una `SECRET_KEY` larga y aleatoria.
