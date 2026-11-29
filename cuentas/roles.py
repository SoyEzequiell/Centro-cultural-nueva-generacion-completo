"""Roles del sistema y control de acceso por módulo (fuente única de verdad)."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

ADMIN, COORDINACION, RECEPCION, PROFESOR = "Administración", "Coordinación", "Recepción", "Profesor"

# clave = nombre de URL del módulo; valor = etiqueta del menú
VISTAS = {
    "inicio": "Inicio", "talleres": "Talleres", "participantes": "Participantes",
    "inscripciones": "Inscripciones", "asistencia": "Asistencia", "atencion": "Atención",
    "reportes": "Reportes", "gestion": "Gestión",
}
ROLES = {
    RECEPCION: ["inicio", "talleres", "participantes", "inscripciones", "atencion"],
    PROFESOR: ["inicio", "talleres", "asistencia"],
    COORDINACION: ["inicio", "talleres", "asistencia", "atencion", "reportes"],
    ADMIN: list(VISTAS),
}
# Si un usuario tuviera varios grupos, gana el de más permisos (resultado determinista).
PRIORIDAD = [ADMIN, COORDINACION, RECEPCION, PROFESOR]


def rol_de(user) -> str:
    if not getattr(user, "is_authenticated", False):
        return ""
    if user.is_superuser:
        return ADMIN
    grupos = {g.name for g in user.groups.all()}  # aprovecha prefetch_related("groups")
    return next((r for r in PRIORIDAD if r in grupos), "")


def vistas_de(user) -> list[tuple[str, str]]:
    return [(k, VISTAS[k]) for k in ROLES.get(rol_de(user), [])]


def tiene_acceso(user, vista: str) -> bool:
    return vista in ROLES.get(rol_de(user), [])


def vista_permitida(nombre: str):
    """Decorador: exige sesión iniciada y que el rol tenga el módulo `nombre`."""
    def deco(fn):
        @login_required
        @wraps(fn)
        def interno(request, *a, **kw):
            if not tiene_acceso(request.user, nombre):
                raise PermissionDenied
            return fn(request, *a, **kw)
        return interno
    return deco


def puede_editar_talleres(user) -> bool:
    return rol_de(user) in (COORDINACION, ADMIN)


def es_profesor(user) -> bool:
    return rol_de(user) == PROFESOR


def es_admin(user) -> bool:
    return rol_de(user) == ADMIN
