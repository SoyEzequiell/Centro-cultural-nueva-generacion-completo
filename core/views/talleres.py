from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from cuentas.roles import puede_editar_talleres, vista_permitida

from .. import selectors
from ..forms import TallerForm
from ..models import Categoria, Taller


@vista_permitida("talleres")
def lista(request):
    q, c, e = request.GET.get("q", "").strip(), request.GET.get("c", ""), request.GET.get("e", "")
    return render(request, "pages/talleres/lista.html", {
        "vista": "talleres", "talleres": selectors.buscar_talleres(request.user, q=q, categoria=c, estado=e),
        "categorias": Categoria.objects.filter(activa=True), "estados": Taller.ESTADOS_FILTRO,
        "q": q, "c": c, "e": e, "editar": puede_editar_talleres(request.user)})


@vista_permitida("talleres")
def formulario(request, pk=None):
    if not puede_editar_talleres(request.user):
        messages.error(request, "Tu rol no puede editar talleres.")
        return redirect("talleres")
    obj = get_object_or_404(Taller, pk=pk) if pk else None
    form = TallerForm(request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        t = form.save()
        messages.success(request, f"Taller «{t.nombre}» guardado")
        return redirect("talleres")
    return render(request, "pages/compartidas/form.html", {
        "vista": "talleres", "form": form, "titulo": "Editar taller" if obj else "Nuevo taller",
        "volver": reverse("talleres")})
