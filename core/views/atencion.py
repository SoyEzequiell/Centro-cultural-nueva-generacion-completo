from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from cuentas.roles import vista_permitida

from .. import selectors
from ..forms import SolicitudForm
from ..models import Solicitud
from ..services import ReglaNegocio
from ..services import atencion as servicio
from ._util import url_con


@vista_permitida("atencion")
def vista(request):
    form = SolicitudForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        servicio.registrar(form, request.user)
        messages.success(request, "Solicitud registrada")
        return redirect("atencion")
    estado = request.GET.get("estado", "")
    return render(request, "pages/atencion/lista.html", {
        "vista": "atencion", "form": form, "estado": estado, "solicitudes": selectors.solicitudes(estado),
        "n_pendientes": Solicitud.objects.pendientes().count()})


@vista_permitida("atencion")
@require_POST
def atender(request, pk):
    try:
        s, liberado = servicio.alternar_atencion(solicitud_id=pk, usuario=request.user)
    except ReglaNegocio as e:
        messages.error(request, str(e))
    else:
        if s.atendida:
            messages.success(request, "Solicitud atendida" + ("; el cupo quedó libre" if liberado else ""))
        else:
            messages.info(request, "Solicitud reabierta")
    return redirect(url_con("atencion", estado=request.POST.get("estado", "")))
