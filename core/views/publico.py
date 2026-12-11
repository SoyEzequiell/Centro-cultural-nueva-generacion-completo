from django.shortcuts import render

from gestion.conf import obtener_config

from ..models import Taller


def inicio(request):
    talleres = Taller.objects.con_conteo().select_related("categoria").filter(estado="")
    return render(request, "pages/base/inicio.html", {
        "cfg": obtener_config(request),
        "talleres": talleres,
    })
