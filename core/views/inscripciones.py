from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from cuentas.roles import es_profesor, puede_gestionar_inscripciones, vista_permitida

from ..exports import respuesta_csv
from ..models import Inscripcion, Participante, Taller
from ..services import ReglaNegocio
from ..services import inscripciones as servicio
from ._util import url_con


@vista_permitida("inscripciones")
def vista(request):
    talleres_qs = Taller.objects.con_conteo().select_related("categoria")
    if es_profesor(request.user):
        talleres_qs = talleres_qs.filter(docente=request.user)
    talleres = list(talleres_qs)
    sel = request.GET.get("t") or (str(talleres[0].pk) if talleres else "")
    taller = next((t for t in talleres if str(t.pk) == sel), talleres[0] if talleres else None)
    padron = list(taller.inscripciones.filter(estado=Inscripcion.ACTIVA).select_related(
        "participante", "registrada_por")) if taller else []
    if taller and request.GET.get("exportar") == "csv":
        if es_profesor(request.user):
            columnas = ["N.º", "Participante", "Inscrito el"]
            filas = ((n, i.participante.nombres, i.fecha) for n, i in enumerate(padron, 1))
        else:
            columnas = ["N.º", "Participante", "Teléfono", "Correo", "Inscrito el"]
            filas = ((n, i.participante.nombres, i.participante.telefono, i.participante.correo, i.fecha)
                     for n, i in enumerate(padron, 1))
        return respuesta_csv(f"padron-{taller.pk}.csv", columnas, filas)
    return render(request, "pages/inscripciones/lista.html", {
        "vista": "inscripciones", "talleres": talleres, "taller": taller, "padron": padron,
        "participantes": Participante.objects.filter(activo=True), "es_profesor": es_profesor(request.user)})


@vista_permitida("inscripciones")
@require_POST
def inscribir(request):
    if not puede_gestionar_inscripciones(request.user):
        raise PermissionDenied
    tid = request.POST.get("taller", "")
    try:
        ins = servicio.inscribir(participante_id=request.POST.get("participante"), taller_id=tid, usuario=request.user)
    except ReglaNegocio as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"{ins.participante.nombres} inscrito/a. Quedan {ins.taller.cupos} cupo(s).")
    return redirect(url_con("inscripciones", t=tid if tid.isdigit() else ""))


@vista_permitida("inscripciones")
@require_POST
def retirar(request, pk):
    if not puede_gestionar_inscripciones(request.user):
        raise PermissionDenied
    try:
        ins = servicio.retirar(inscripcion_id=pk, usuario=request.user)
    except ReglaNegocio as e:
        messages.error(request, str(e))
        return redirect("inscripciones")
    messages.success(request, f"Se canceló la inscripción de {ins.participante.nombres}; el cupo quedó libre.")
    return redirect(url_con("inscripciones", t=ins.taller_id))
