from .models import Configuracion


def obtener_config(request=None) -> Configuracion:
    """Configuración vigente. Con `request`, se consulta una sola vez por petición.

    No se guarda en caché entre peticiones a propósito: con varios procesos (gunicorn)
    una caché en memoria quedaría desactualizada en los demás tras un cambio en /gestion/.
    """
    if request is None:
        return Configuracion.actual()
    cfg = getattr(request, "_configuracion_cc", None)
    if cfg is None:
        cfg = Configuracion.actual()
        request._configuracion_cc = cfg
    return cfg
