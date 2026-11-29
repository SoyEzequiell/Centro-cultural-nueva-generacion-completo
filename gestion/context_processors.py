from django.conf import settings
from django.urls import NoReverseMatch, reverse

from .conf import obtener_config


def _rgb(hex_: str, defecto: str = "#012963") -> tuple[int, int, int]:
    h = (hex_ or "").lstrip("#")
    try:
        if len(h) != 6:
            raise ValueError
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return _rgb(defecto) if hex_ != defecto else (1, 41, 99)


def _aclarar(rgb, factor: float) -> tuple[int, int, int]:
    return tuple(round(c + (255 - c) * factor) for c in rgb)


def _oscurecer(rgb, factor: float) -> tuple[int, int, int]:
    return tuple(round(c * (1 - factor)) for c in rgb)


def _hex(rgb) -> str:
    return "#%02x%02x%02x" % tuple(rgb)


def paleta(cfg) -> dict:
    """Colores derivados de la marca, para el tema claro y el oscuro."""
    p, a = _rgb(cfg.color_primario), _rgb(cfg.color_acento, "#0072D2")
    p_osc = _aclarar(p, 0.45)  # en modo oscuro, el primario se aclara para mantener contraste
    return {
        "primario": _hex(p), "primario_rgb": "%d,%d,%d" % p,
        "primario_hover": _hex(_oscurecer(p, 0.15)),
        "primario_oscuro": _hex(p_osc), "primario_oscuro_rgb": "%d,%d,%d" % p_osc,
        "primario_oscuro_hover": _hex(_aclarar(p_osc, 0.2)),
        "acento": _hex(a), "acento_rgb": "%d,%d,%d" % a,
    }


def marca(request):
    cfg = obtener_config(request)
    google_url = ""
    disponible = settings.GOOGLE_HABILITADO and cfg.google_login_activo
    if disponible:
        try:
            google_url = reverse("google_login")
        except NoReverseMatch:
            disponible = False
    return {"cfg": cfg, "paleta": paleta(cfg), "google_disponible": disponible,
            "google_login_url": google_url}
