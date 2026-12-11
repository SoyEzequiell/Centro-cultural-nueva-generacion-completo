from django.contrib import messages
from django.shortcuts import redirect, render

from cuentas.roles import es_profesor, vista_permitida
from gestion.conf import obtener_config

from .. import selectors
from ..exports import respuesta_csv
from ..services import ReglaNegocio
from ..services import asistencia as servicio
from ._util import url_con


@vista_permitida("asistencia")
def vista(request):
    ts = selectors.talleres_asistencia(request.user)
    ctx = {"vista": "asistencia", "ts": ts, "es_profesor": es_profesor(request.user)}
    if not ts:
        return render(request, "pages/asistencia/lista.html", ctx)
    datos = request.POST if request.method == "POST" else request.GET
    taller = next((t for t in ts if str(t.pk) == datos.get("t", "")), ts[0])
    fecha, aviso = servicio.interpretar_fecha(datos.get("f"))
    if aviso:
        messages.warning(request, aviso)

    if request.method == "POST":
        if aviso:  # no se guarda con una fecha corregida automáticamente
            return redirect(url_con("asistencia", t=taller.pk, f=fecha.isoformat()))
        estados = {
            int(k[7:]): v
            for k, v in request.POST.items()
            if k.startswith("estado_") and k[7:].isdigit()
        }
        try:
            pr, total = servicio.registrar(
                taller=taller, fecha=fecha,
                presentes_ids=request.POST.getlist("presente"),
                estados=estados or None,
                tema=request.POST.get("tema", ""),
                usuario=request.user,
            )
        except ReglaNegocio as e:
            messages.error(request, str(e))
        else:
            messages.success(request, f"Asistencia del {fecha:%d/%m/%Y} guardada: {pr} de {total} presentes")
        return redirect(url_con("asistencia", t=taller.pk, f=fecha.isoformat()))

    cfg = obtener_config(request)
    resumen = selectors.resumen_asistencia(taller, fecha, cfg.umbral_inasistencias)
    if request.GET.get("exportar") == "csv":
        return respuesta_csv(f"asistencia-{taller.pk}.csv", ["Participante", "Asistencias", "Sesiones", "Faltas", "Porcentaje"],
                             ((r["p"].nombres, r["pr"], r["total"], r["faltas"], f'{r["pc"]}%') for r in resumen["filas"]))
    return render(request, "pages/asistencia/lista.html", {
        **ctx, **resumen, "taller": taller, "fecha": fecha, "hoy": servicio.interpretar_fecha(None)[0],
        "umbral": cfg.umbral_inasistencias})
