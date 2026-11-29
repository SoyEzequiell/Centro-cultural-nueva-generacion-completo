from datetime import date

from django.db import transaction
from django.utils import timezone

from ..models import Asistencia, Taller
from . import ReglaNegocio


def interpretar_fecha(valor: str | None) -> tuple[date, str | None]:
    """Convierte el parámetro de fecha. Devuelve (fecha, aviso) — el aviso explica correcciones."""
    hoy = timezone.localdate()
    if not valor:
        return hoy, None
    try:
        f = date.fromisoformat(valor)
    except ValueError:
        return hoy, "La fecha no es válida; se muestra la de hoy."
    if f > hoy:
        return hoy, "No se puede registrar asistencia en fechas futuras; se muestra la de hoy."
    return f, None


def registrar(*, taller: Taller, fecha: date, presentes_ids, usuario) -> tuple[int, int]:
    """Guarda el pase de lista completo del día. Devuelve (presentes, total)."""
    if fecha > timezone.localdate():
        raise ReglaNegocio("No se puede registrar asistencia en fechas futuras.")
    if taller.estado == Taller.CANCELADO:
        raise ReglaNegocio("El taller está cancelado.")
    alumnos = list(taller.inscripciones.values_list("participante_id", flat=True))
    marcados = {int(x) for x in presentes_ids if str(x).isdigit()} & set(alumnos)
    with transaction.atomic():
        for pid in alumnos:
            Asistencia.objects.update_or_create(
                taller=taller, participante_id=pid, fecha=fecha,
                defaults={"presente": pid in marcados, "registrada_por": usuario})
    return len(marcados), len(alumnos)
