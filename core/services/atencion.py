from django.db import transaction
from django.utils import timezone

from ..models import Inscripcion, Solicitud
from . import ReglaNegocio
from .inscripciones import retirar


def registrar(form, usuario) -> Solicitud:
    s = form.save(commit=False)
    s.fecha = timezone.localdate()
    s.save()
    return s


def alternar_atencion(*, solicitud_id, usuario) -> tuple[Solicitud, bool]:
    """Marca como atendida (o reabre) una solicitud. Devuelve (solicitud, cupo_liberado).

    Si el tipo libera cupo (p. ej. Cancelación) se retira la inscripción en la misma transacción.
    Reabrirla no vuelve a inscribir al participante.
    """
    with transaction.atomic():
        try:
            s = Solicitud.objects.select_for_update().get(pk=solicitud_id)
        except (Solicitud.DoesNotExist, ValueError):
            raise ReglaNegocio("La solicitud no existe.")
        liberado = False
        if not s.atendida:
            if s.tipo.libera_cupo and s.taller_id:
                inscripcion = Inscripcion.objects.filter(
                    participante_id=s.participante_id, taller_id=s.taller_id,
                    estado=Inscripcion.ACTIVA).first()
                if inscripcion:
                    retirar(inscripcion_id=inscripcion.pk, usuario=usuario)
                    liberado = True
            s.atendida, s.atendida_por, s.fecha_atencion = True, usuario, timezone.now()
        else:
            s.atendida, s.atendida_por, s.fecha_atencion = False, None, None
        s.save(update_fields=["atendida", "atendida_por", "fecha_atencion"])
        return s, liberado
