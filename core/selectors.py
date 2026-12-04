"""Consultas de solo lectura, optimizadas (sin N+1). Las vistas las usan para armar pantallas."""
from collections import Counter, defaultdict
from datetime import date

from django.db.models import Count, Q

from cuentas.roles import es_profesor

from .models import Asistencia, Categoria, Inscripcion, Participante, Solicitud, Taller


# ------------------------------------------------------------------ talleres
def talleres_visibles(user):
    """Profesores ven sus talleres asignados; el resto, todos."""
    qs = Taller.objects.con_conteo().select_related("categoria", "docente")
    return qs.filter(docente=user) if es_profesor(user) else qs


def buscar_talleres(user, *, q="", categoria="", estado=""):
    qs = talleres_visibles(user)
    if categoria.isdigit():
        qs = qs.filter(categoria_id=int(categoria))
    if q:
        qs = qs.filter(Q(nombre__icontains=q) | Q(profesor__icontains=q) | Q(horario__icontains=q))
    return qs.por_estado(estado)


def talleres_asistencia(user) -> list[Taller]:
    """Talleres con alumnos donde el usuario puede pasar lista."""
    return list(talleres_visibles(user).filter(n_inscritos__gt=0).exclude(estado=Taller.CANCELADO))


# ------------------------------------------------------------------ panel de inicio
def panel(user, vistas: list[str]) -> dict:
    talleres = list(Taller.objects.con_conteo().select_related("categoria"))
    activos = [t for t in talleres if not t.estado]
    pendientes = Solicitud.objects.pendientes()
    tarjetas = [
        ("Talleres activos", len(activos), "talleres"),
        ("Participantes", Participante.objects.filter(activo=True).count(), "participantes"),
        ("Cupos libres", sum(t.cupos for t in activos), "inscripciones"),
        ("Solicitudes pendientes", pendientes.count(), "atencion"),
    ]
    return {
        "tarjetas": [(etiqueta, n, v if v in vistas else None) for etiqueta, n, v in tarjetas],
        "mis_talleres": [t for t in talleres if t.docente_id == user.pk] if es_profesor(user) else [],
        "casi_llenos": sorted((t for t in activos if t.cupos <= 2), key=lambda t: t.cupos)[:5],
        "pendientes": list(pendientes.select_related("participante", "taller", "tipo")[:5])
        if "atencion" in vistas else [],
        "recientes": list(Inscripcion.objects.select_related("participante", "taller")
                          .order_by("-fecha", "-id")[:5]) if "inscripciones" in vistas else [],
    }


# ------------------------------------------------------------------ participantes
def buscar_participantes(q="", estado="activos"):
    qs = Participante.objects.annotate(n=Count("inscripciones")).order_by("nombres", "id")
    if estado == "activos":
        qs = qs.filter(activo=True)
    elif estado == "baja":
        qs = qs.filter(activo=False)
    if q:
        qs = qs.filter(Q(nombres__icontains=q) | Q(correo__icontains=q) | Q(telefono__icontains=q))
    return qs


def historial(participante: Participante) -> dict:
    ins = list(participante.inscripciones.select_related("taller", "taller__categoria"))
    resumen = defaultdict(lambda: [0, 0])
    for taller_id, presente in participante.asistencias.values_list("taller_id", "presente"):
        resumen[taller_id][0] += presente
        resumen[taller_id][1] += 1
    filas = []
    for i in ins:
        pr, total = resumen[i.taller_id]
        filas.append({"i": i, "pr": pr, "total": total, "pc": round(pr / total * 100) if total else None})
    total_pr = sum(v[0] for v in resumen.values())
    total = sum(v[1] for v in resumen.values())
    return {"filas": filas, "pc_global": round(total_pr / total * 100) if total else None,
            "solicitudes": participante.solicitudes.select_related("taller", "tipo", "atendida_por")}


# ------------------------------------------------------------------ asistencia
def resumen_asistencia(taller: Taller, fecha: date, umbral: int) -> dict:
    alumnos = [i.participante for i in taller.inscripciones.select_related("participante")]
    acumulado = defaultdict(lambda: [0, 0])
    del_dia = {}
    for pid, presente, f in Asistencia.objects.filter(taller=taller).values_list("participante_id", "presente", "fecha"):
        acumulado[pid][0] += presente
        acumulado[pid][1] += 1
        if f == fecha:
            del_dia[pid] = presente
    filas = []
    for a in alumnos:
        pr, total = acumulado[a.pk]
        faltas = total - pr
        pc = round(pr / total * 100) if total else 0
        nivel = "danger" if faltas >= umbral else ("warning" if faltas >= max(umbral - 1, 1) else "")
        filas.append({"p": a, "marcado": del_dia.get(a.pk, True), "pr": pr, "total": total, "pc": pc,
                      "faltas": faltas, "nivel": nivel, "frecuente": total >= 2 and pc >= 80})
    sesiones = Asistencia.objects.filter(taller=taller).values("fecha").distinct().count()
    return {"filas": filas, "guardada": bool(del_dia), "sesiones": sesiones}


# ------------------------------------------------------------------ atención
def solicitudes(estado=""):
    qs = Solicitud.objects.select_related("participante", "taller", "tipo", "atendida_por")
    if estado == "pendientes":
        return qs.filter(atendida=False)
    if estado == "atendidas":
        return qs.filter(atendida=True)
    return qs


# ------------------------------------------------------------------ reportes
def reportes() -> dict:
    talleres = list(Taller.objects.con_conteo().select_related("categoria"))
    fechas = Inscripcion.objects.values_list("fecha", flat=True)
    por_mes = Counter(f.strftime("%Y-%m") for f in fechas)
    meses = sorted(por_mes)
    total_asis = Asistencia.objects.count()
    presentes = Asistencia.objects.filter(presente=True).count()
    n_ins = len(fechas)
    kpis = [
        ("Participantes activos", Participante.objects.filter(activo=True).count()),
        ("Matriculados", Inscripcion.objects.values("participante").distinct().count()),
        ("Inscripciones", n_ins),
        ("Cupos libres", sum(t.cupos for t in talleres if not t.estado)),
        ("Talleres llenos", sum(1 for t in talleres if t.estado_visible == "lleno")),
        ("Asistencia media", f"{round(presentes / total_asis * 100)}%" if total_asis else "—"),
    ]
    top = sorted(talleres, key=lambda t: (t.inscritos / t.capacidad) if t.capacidad else 0, reverse=True)
    por_cat = Counter()
    for t in talleres:
        por_cat[t.categoria_id] += t.inscritos
    cats = [c for c in Categoria.objects.all() if por_cat[c.pk]]
    return {
        "kpis": kpis, "top": top,
        "datos": {
            "talleres": [t.nombre for t in talleres], "inscritos": [t.inscritos for t in talleres],
            "capacidad": [t.capacidad for t in talleres],
            "meses": meses, "matriculas": [por_mes[m] for m in meses],
            "categorias": [c.nombre for c in cats], "por_categoria": [por_cat[c.pk] for c in cats],
            "colores": [c.color for c in cats],
        },
    }
