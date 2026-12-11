from datetime import date

from django.db import transaction
from django.utils import timezone

from ..models import Asistencia, Inscripcion, SesionAsistencia, Taller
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


def registrar(*, taller: Taller, fecha: date, presentes_ids=(), estados: dict[int, str] | None = None,
              tema: str = "", usuario=None) -> tuple[int, int]:
    """Guarda el pase de lista completo del día. Devuelve (presentes, total)."""
    if fecha > timezone.localdate():
        raise ReglaNegocio("No se puede registrar asistencia en fechas futuras.")
    if taller.estado == Taller.CANCELADO:
        raise ReglaNegocio("El taller está cancelado.")
    alumnos = list(taller.inscripciones.filter(
        estado=Inscripcion.ACTIVA).values_list("participante_id", flat=True))
    validos = {Asistencia.PRESENTE, Asistencia.TARDANZA, Asistencia.FALTA}
    marcados = {int(x) for x in presentes_ids if str(x).isdigit()} & set(alumnos)
    presentes_count = 0
    with transaction.atomic():
        for pid in alumnos:
            if estados and pid in estados and estados[pid] in validos:
                est = estados[pid]
            else:
                est = Asistencia.PRESENTE if pid in marcados else Asistencia.FALTA
            presente = est != Asistencia.FALTA
            if presente:
                presentes_count += 1
            Asistencia.objects.update_or_create(
                taller=taller, participante_id=pid, fecha=fecha,
                defaults={"presente": presente, "estado": est, "registrada_por": usuario})
        tema_limpio = tema.strip()[:200]
        if tema_limpio or SesionAsistencia.objects.filter(taller=taller, fecha=fecha).exists():
            SesionAsistencia.objects.update_or_create(
                taller=taller, fecha=fecha,
                defaults={"tema": tema_limpio, "registrada_por": usuario})
    return presentes_count, len(alumnos)
