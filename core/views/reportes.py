from django.shortcuts import render

from cuentas.roles import vista_permitida

from .. import selectors
from ..exports import respuesta_csv
from ..forms import ReportesForm
from gestion.models import Configuracion


@vista_permitida("reportes")
def vista(request):
    form = ReportesForm(request.GET)
    contexto = {"vista": "reportes", "form": form, "hay_datos": form.is_valid()}
    if not form.is_valid():
        return render(request, "pages/reportes/inicio.html", contexto)
    desde, hasta = form.cleaned_data["desde"], form.cleaned_data["hasta"]
    datos = selectors.reportes(
        desde=desde, hasta=hasta, umbral_inasistencias=Configuracion.actual().umbral_inasistencias)
    if request.GET.get("exportar") == "csv":
        return respuesta_csv("reporte-talleres.csv",
                             ["Taller", "Categoría", "Profesor", "Horario", "Inscripciones del período",
                              "Inscritos activos", "Capacidad", "Cupos libres", "Ocupación", "Estado"],
                             ((t.nombre, t.categoria.nombre, t.profesor, t.horario, t.inscripciones_periodo,
                               t.inscritos, t.capacidad, t.cupos, f"{t.porcentaje}%", t.estado_info[0])
                              for t in datos["top"]))
    return render(request, "pages/reportes/inicio.html", {
        **contexto, **datos, "desde": desde, "hasta": hasta})
