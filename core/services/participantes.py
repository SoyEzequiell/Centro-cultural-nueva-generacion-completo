from django.db import transaction

from ..models import Inscripcion, Participante
from .inscripciones import retirar


def dar_de_baja(participante: Participante, usuario=None) -> int:
    """Da de baja al participante y cancela sus inscripciones activas sin borrar el historial."""
    with transaction.atomic():
        inscripciones = list(Inscripcion.objects.filter(
            participante=participante, estado=Inscripcion.ACTIVA))
        for inscripcion in inscripciones:
            retirar(inscripcion_id=inscripcion.pk, usuario=usuario)
        participante.activo = False
        participante.save(update_fields=["activo"])
    return len(inscripciones)


def reactivar(participante: Participante) -> None:
    participante.activo = True
    participante.save(update_fields=["activo"])
