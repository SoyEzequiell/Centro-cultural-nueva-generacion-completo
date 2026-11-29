from django.db import IntegrityError, transaction
from django.utils import timezone

from gestion.conf import obtener_config

from ..models import Inscripcion, Participante, Taller
from . import ReglaNegocio


def inscribir(*, participante_id, taller_id, usuario, cfg=None) -> Inscripcion:
    """Inscribe sin sobreventa ni duplicados.

    El taller se bloquea (select_for_update en PostgreSQL; transacción IMMEDIATE en SQLite)
    y los cupos se cuentan dentro de la misma transacción.
    """
    cfg = cfg or obtener_config()
    try:
        with transaction.atomic():
            taller = Taller.objects.select_for_update().get(pk=taller_id)
            participante = Participante.objects.get(pk=participante_id)
            if not participante.activo:
                raise ReglaNegocio(f"{participante.nombres} está dado/a de baja; reactívalo/a primero.")
            if taller.estado:
                raise ReglaNegocio(f"No se puede inscribir: el taller está {taller.get_estado_display().lower()}.")
            if taller.inscripciones.filter(participante=participante).exists():
                raise ReglaNegocio("El participante ya está inscrito en ese taller.")
            if taller.inscripciones.count() >= taller.capacidad:
                raise ReglaNegocio("Inscripción bloqueada: el taller no tiene vacantes.")
            limite = cfg.max_talleres_por_participante
            if limite and participante.inscripciones.filter(taller__estado="").count() >= limite:
                raise ReglaNegocio(f"Se alcanzó el máximo de {limite} talleres activos por participante.")
            return Inscripcion.objects.create(participante=participante, taller=taller,
                                              fecha=timezone.localdate(), registrada_por=usuario)
    except IntegrityError:
        raise ReglaNegocio("El participante ya está inscrito en ese taller.")
    except (Taller.DoesNotExist, Participante.DoesNotExist, ValueError, TypeError):
        raise ReglaNegocio("Elige un participante y un taller válidos.")


def retirar(*, inscripcion_id) -> Inscripcion:
    """Retira una inscripción y libera el cupo. Devuelve la inscripción eliminada."""
    with transaction.atomic():
        try:
            ins = Inscripcion.objects.select_for_update().select_related("taller", "participante").get(pk=inscripcion_id)
        except (Inscripcion.DoesNotExist, ValueError):
            raise ReglaNegocio("La inscripción ya no existe.")
        ins.delete()
        return ins
