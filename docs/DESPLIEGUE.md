# Despliegue

## Variables de entorno

Ver `.env.example` (todas son opcionales en local). En producción como mínimo:
`SECRET_KEY`, `DEBUG=0`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `ADMIN_USER`, `ADMIN_PASSWORD`.

## Render

- Build Command: `./build.sh` · Start Command: `gunicorn config.wsgi`
- Añade un **Persistent Disk** montado en `/data` y define `DB_PATH=/data/db.sqlite3` y
  `MEDIA_ROOT=/data/media`. Sin disco, la base de datos y los logos se borran en cada despliegue.
  Alternativa: PostgreSQL con `DATABASE_URL` (añade `psycopg[binary]` a requirements.txt).
- Render define `RENDER_EXTERNAL_HOSTNAME`; el sistema lo añade a los hosts permitidos y activa
  `PROXY_CONFIABLE` para leer bien la IP del cliente.
- Añade la URI de Google de producción en Google Cloud Console (ver GOOGLE_OAUTH.md).

## Otro servidor (Nginx + gunicorn)

`PROXY_CONFIABLE=1` solo si Nginx está delante y añade `X-Forwarded-For` y `X-Forwarded-Proto`.
Sirve `/static/` (tras `collectstatic`) y, si hay mucho tráfico, `/media/` directamente desde Nginx.
Activa `SSL_REDIRECT=1` y `HSTS_SECONDS=31536000` una vez que HTTPS funcione.

## Copias de seguridad

SQLite: copia `db.sqlite3` y la carpeta `media/` (con el servidor detenido o usando `sqlite3 .backup`).
PostgreSQL: `pg_dump`.
