"""Protección del login: IP real del cliente y bloqueo por intentos fallidos."""
from datetime import timedelta
from ipaddress import ip_address

from django.conf import settings
from django.utils import timezone

from .models import IntentoAcceso


def _ip_valida(valor: str) -> str | None:
    try:
        return str(ip_address(valor.strip()))
    except ValueError:
        return None


def ip_cliente(request) -> str | None:
    """Usa X-Forwarded-For solo detrás de un proxy confiable (PROXY_CONFIABLE=1).

    El proxy añade la IP que se le conectó al final de la cabecera; lo que hay antes
    lo pudo escribir el cliente. Por eso se toma la entrada a PROXY_SALTOS desde el final.
    """
    if settings.PROXY_CONFIABLE:
        partes = [p for p in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if p.strip()]
        if len(partes) >= settings.PROXY_SALTOS:
            ip = _ip_valida(partes[-settings.PROXY_SALTOS])
            if ip:
                return ip
    return _ip_valida(request.META.get("REMOTE_ADDR", ""))


def _normalizar(usuario: str) -> str:
    return (usuario or "").strip().lower()[:150]


def minutos_bloqueo(usuario: str, ip: str | None, cfg) -> int:
    """Devuelve los minutos de bloqueo vigentes (0 si puede intentar)."""
    desde = timezone.now() - timedelta(minutes=cfg.login_bloqueo_minutos)
    recientes = IntentoAcceso.objects.filter(exitoso=False, fecha__gte=desde)
    por_usuario = recientes.filter(usuario=_normalizar(usuario), ip=ip).count()
    # Límite adicional por IP para frenar el "rociado" de contraseñas entre muchos usuarios.
    por_ip = recientes.filter(ip=ip).count() if ip else 0
    if por_usuario >= cfg.login_intentos_max or por_ip >= cfg.login_intentos_max * 5:
        return cfg.login_bloqueo_minutos
    return 0


def registrar_intento(usuario: str, ip: str | None, exitoso: bool) -> None:
    u = _normalizar(usuario)
    if exitoso:
        IntentoAcceso.objects.filter(usuario=u, ip=ip, exitoso=False).delete()
    IntentoAcceso.objects.create(usuario=u, ip=ip, exitoso=exitoso)
    # Limpieza: se conserva solo el último mes.
    IntentoAcceso.objects.filter(fecha__lt=timezone.now() - timedelta(days=30)).delete()
