from django.shortcuts import render

from cuentas.roles import vista_permitida

from .. import selectors
from ..exports import respuesta_csv


@vista_permitida("reportes")
def vista(request):
    datos = selectors.reportes()
    if request.GET.get("exportar") == "csv":
        return respuesta_csv("reporte-talleres.csv",
                             ["Taller", "Categoría", "Profesor", "Horario", "Capacidad", "Inscritos", "Cupos libres",
                              "Ocupación", "Estado"],
                             ((t.nombre, t.categoria.nombre, t.profesor, t.horario, t.capacidad, t.inscritos, t.cupos,
                               f"{t.porcentaje}%", t.estado_info[0]) for t in datos["top"]))
    return render(request, "core/reportes.html", {"vista": "reportes", **datos})
