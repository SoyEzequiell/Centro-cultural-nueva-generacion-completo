from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from cuentas.roles import vista_permitida

from ..exports import respuesta_csv
from ..models import Participante, Taller
from ..services import ReglaNegocio
from ..services import inscripciones as servicio
from ._util import url_con


@vista_permitida("inscripciones")
def vista(request):
    talleres = list(Taller.objects.con_conteo().select_related("categoria"))
    sel = request.GET.get("t") or (str(talleres[0].pk) if talleres else "")
    taller = next((t for t in talleres if str(t.pk) == sel), None)
    padron = list(taller.inscripciones.select_related("participante", "registrada_por")) if taller else []
    if taller and request.GET.get("exportar") == "csv":
        return respuesta_csv(f"padron-{taller.pk}.csv", ["N.º", "Participante", "Teléfono", "Correo", "Inscrito el"],
                             ((n, i.participante.nombres, i.participante.telefono, i.participante.correo, i.fecha)
                              for n, i in enumerate(padron, 1)))
    return render(request, "core/inscripciones.html", {
        "vista": "inscripciones", "talleres": talleres, "taller": taller, "padron": padron,
        "participantes": Participante.objects.filter(activo=True)})


@vista_permitida("inscripciones")
@require_POST
def inscribir(request):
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
    try:
        ins = servicio.retirar(inscripcion_id=pk)
    except ReglaNegocio as e:
        messages.error(request, str(e))
        return redirect("inscripciones")
    messages.success(request, f"Se retiró a {ins.participante.nombres}; el cupo quedó libre.")
    return redirect(url_con("inscripciones", t=ins.taller_id))
