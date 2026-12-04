"""
Ajustes del proyecto Centro Cultural.

Todo lo sensible o dependiente del entorno se lee de variables de entorno
(o de un archivo .env en la raíz del proyecto). Ver .env.example.
"""
import os
from importlib.util import find_spec
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- utilidades
def _cargar_env(ruta: Path) -> None:
    """Carga KEY=VALOR de un .env sin pisar variables ya definidas en el sistema.

    Si una clave aparece varias veces en el archivo, gana la última (como en python-dotenv).
    """
    if not ruta.exists():
        return
    valores = {}
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        valores[clave.strip()] = valor.strip().strip('"').strip("'")
    for clave, valor in valores.items():
        os.environ.setdefault(clave, valor)


def env_bool(nombre: str, defecto: bool = False) -> bool:
    v = os.environ.get(nombre)
    return defecto if v is None else v.strip().lower() in ("1", "true", "si", "sí", "yes", "on")


def env_list(nombre: str, defecto: str = "") -> list[str]:
    return [x.strip() for x in os.environ.get(nombre, defecto).split(",") if x.strip()]


_cargar_env(BASE_DIR / ".env")

# ---------------------------------------------------------------- núcleo
DEBUG = env_bool("DEBUG", True)
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-inseguro-cambiar-en-produccion")
if not DEBUG and SECRET_KEY.startswith("dev-"):
    raise RuntimeError("Define SECRET_KEY (cadena larga y aleatoria) cuando DEBUG=0.")

RENDER_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "*" if DEBUG else "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_HOST}")

# IP real del cliente: solo se confía en X-Forwarded-For si hay un proxy propio delante
# (Render, Nginx...). Sin proxy, esa cabecera la puede falsificar cualquiera.
PROXY_CONFIABLE = env_bool("PROXY_CONFIABLE", bool(RENDER_HOST))
PROXY_SALTOS = int(os.environ.get("PROXY_SALTOS", "1"))

# ---------------------------------------------------------------- Google OAuth (django-allauth)
ALLAUTH_INSTALADO = find_spec("allauth") is not None
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
GOOGLE_HABILITADO = ALLAUTH_INSTALADO and bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET)

# ---------------------------------------------------------------- aplicaciones
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",
    "cuentas.apps.CuentasConfig",
    "gestion.apps.GestionConfig",
    "core.apps.CoreConfig",
]
if ALLAUTH_INSTALADO:
    INSTALLED_APPS += [
        "allauth",
        "allauth.account",
        "allauth.socialaccount",
        "allauth.socialaccount.providers.google",
    ]
SITE_ID = 1

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if ALLAUTH_INSTALADO:
    MIDDLEWARE.append("allauth.account.middleware.AccountMiddleware")

AUTHENTICATION_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]
if ALLAUTH_INSTALADO:
    AUTHENTICATION_BACKENDS.append("allauth.account.auth_backends.AuthenticationBackend")

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "cuentas.context_processors.menu",
        "gestion.context_processors.marca",
    ]},
}]

# ---------------------------------------------------------------- base de datos
# SQLite por defecto (o en DB_PATH). PostgreSQL con DATABASE_URL=postgres://u:clave@host:5432/base
DATABASE_URL = os.environ.get("DATABASE_URL", "")
if DATABASE_URL.startswith(("postgres://", "postgresql://")):
    from urllib.parse import unquote, urlparse
    _u = urlparse(DATABASE_URL)
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql", "NAME": _u.path.lstrip("/"),
        "USER": unquote(_u.username or ""), "PASSWORD": unquote(_u.password or ""),
        "HOST": _u.hostname or "", "PORT": str(_u.port or ""), "CONN_MAX_AGE": 60,
    }}
else:
    DB_PATH = os.environ.get("DB_PATH", str(BASE_DIR / "db.sqlite3"))
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    # transaction_mode=IMMEDIATE: cada transaction.atomic() toma el bloqueo de escritura al
    # empezar, así dos inscripciones simultáneas no pueden sobrevender un cupo en SQLite.
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": DB_PATH,
                             "OPTIONS": {"timeout": 20, "transaction_mode": "IMMEDIATE"}}}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------- autenticación
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "inicio"
LOGOUT_REDIRECT_URL = "login"
SESSION_COOKIE_AGE = 8 * 60 * 60          # una jornada
SESSION_SAVE_EVERY_REQUEST = True
PASSWORD_RESET_TIMEOUT = 60 * 60 * 2      # enlaces de recuperación válidos 2 horas

# allauth: solo se usa para Google. No hay registro público: el adaptador lo cierra
# y únicamente vincula correos que Administración ya registró.
ACCOUNT_ADAPTER = "cuentas.adapters.CuentaAdapter"
SOCIALACCOUNT_ADAPTER = "cuentas.adapters.GoogleAdapter"
ACCOUNT_EMAIL_VERIFICATION = "none"
SOCIALACCOUNT_AUTO_SIGNUP = False
SOCIALACCOUNT_LOGIN_ON_GET = False        # el botón envía POST con CSRF
SOCIALACCOUNT_EMAIL_AUTHENTICATION = False  # la vinculación la decide nuestro adaptador
SOCIALACCOUNT_STORE_TOKENS = False
SOCIALACCOUNT_PROVIDERS = {"google": {
    "SCOPE": ["profile", "email"],
    "AUTH_PARAMS": {"access_type": "online", "prompt": "select_account"},
}}
if GOOGLE_HABILITADO:
    SOCIALACCOUNT_PROVIDERS["google"]["APP"] = {
        "client_id": GOOGLE_CLIENT_ID, "secret": GOOGLE_CLIENT_SECRET, "key": ""}

# ---------------------------------------------------------------- correo (recuperar contraseña)
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
if EMAIL_HOST:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
    EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
    EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"  # se imprime en la consola
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "no-responder@centrocultural.local")

# ---------------------------------------------------------------- idioma y zona
LANGUAGE_CODE = "es"
TIME_ZONE = "America/Lima"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------- archivos
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", str(BASE_DIR / "media")))
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
FILE_UPLOAD_MAX_MEMORY_SIZE = 3 * 1024 * 1024

from django.contrib.messages import constants as _msg  # noqa: E402
MESSAGE_TAGS = {_msg.ERROR: "danger", _msg.DEBUG: "secondary"}

# ---------------------------------------------------------------- seguridad en producción
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("SSL_REDIRECT", False)
    SECURE_HSTS_SECONDS = int(os.environ.get("HSTS_SECONDS", "0"))
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"
    X_FRAME_OPTIONS = "DENY"

LOGGING = {
    "version": 1, "disable_existing_loggers": False,
    "handlers": {"consola": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["consola"], "level": os.environ.get("LOG_LEVEL", "INFO")},
}
