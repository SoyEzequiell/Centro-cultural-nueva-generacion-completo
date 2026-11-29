from django.db import transaction

from ..models import Inscripcion, Participante


def dar_de_baja(participante: Participante) -> int:
    """Baja controlada: se conserva el historial, se retiran sus inscripciones en talleres
    activos (libera cupos) y ya no puede inscribirse. Devuelve cuántas se retiraron."""
    with transaction.atomic():
        retiradas, _ = Inscripcion.objects.filter(participante=participante, taller__estado="").delete()
        participante.activo = False
        participante.save(update_fields=["activo"])
    return retiradas


def reactivar(participante: Participante) -> None:
    participante.activo = True
    participante.save(update_fields=["activo"])
