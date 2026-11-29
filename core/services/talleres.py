from ..models import Taller
from . import ReglaNegocio


def eliminar(taller: Taller) -> None:
    """Solo se eliminan talleres sin inscritos; si los tiene, se debe cancelar o finalizar."""
    n = taller.inscripciones.count()
    if n:
        raise ReglaNegocio(f"«{taller.nombre}» tiene {n} inscrito(s). Cámbialo a Cancelado o Finalizado, "
                           "o retira primero las inscripciones.")
    taller.delete()
