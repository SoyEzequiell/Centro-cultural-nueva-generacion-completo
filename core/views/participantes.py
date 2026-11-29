from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from cuentas.roles import es_admin, vista_permitida

from .. import selectors
from ..exports import respuesta_csv
from ..forms import ParticipanteForm
from ..models import Participante
from ..services import participantes as servicio


@vista_permitida("participantes")
def lista(request):
    form = ParticipanteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        p = form.save()
        messages.success(request, f"{p.nombres} registrado/a")
        return redirect("participantes")
    q, estado = request.GET.get("q", "").strip(), request.GET.get("estado", "activos")
    qs = selectors.buscar_participantes(q, estado)
    if request.GET.get("exportar") == "csv":
        return respuesta_csv("participantes.csv",
                             ["Nombres", "Edad", "Teléfono", "Correo", "Contacto de emergencia", "Talleres", "Activo"],
                             ((p.nombres, p.edad, p.telefono, p.correo, p.emergencia, p.n, p.activo) for p in qs))
    return render(request, "core/participantes.html", {
        "vista": "participantes", "form": form, "q": q, "estado": estado,
        "pagina": Paginator(qs, 20).get_page(request.GET.get("page")), "es_admin": es_admin(request.user)})


@vista_permitida("participantes")
def editar(request, pk):
    p = get_object_or_404(Participante, pk=pk)
    form = ParticipanteForm(request.POST or None, instance=p)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Datos actualizados")
        return redirect("participante_historial", pk=p.pk)
    return render(request, "core/form.html", {
        "vista": "participantes", "form": form, "titulo": f"Editar · {p.nombres}",
        "volver": reverse("participante_historial", args=[p.pk])})


@vista_permitida("participantes")
@require_POST
def cambiar_estado(request, pk):
    p = get_object_or_404(Participante, pk=pk)
    if p.activo:
        n = servicio.dar_de_baja(p)
        messages.success(request, f"{p.nombres} dado/a de baja" + (f"; se liberaron {n} cupo(s)" if n else ""))
    else:
        servicio.reactivar(p)
        messages.success(request, f"{p.nombres} reactivado/a")
    return redirect("participante_historial", pk=p.pk)


@vista_permitida("participantes")
@require_POST
def eliminar(request, pk):
    if not es_admin(request.user):
        raise PermissionDenied
    p = get_object_or_404(Participante, pk=pk)
    p.delete()
    messages.success(request, f"{p.nombres} eliminado/a definitivamente")
    return redirect("participantes")


@vista_permitida("participantes")
def historial(request, pk):
    p = get_object_or_404(Participante, pk=pk)
    return render(request, "core/historial.html", {
        "vista": "participantes", "p": p, "es_admin": es_admin(request.user), **selectors.historial(p)})
