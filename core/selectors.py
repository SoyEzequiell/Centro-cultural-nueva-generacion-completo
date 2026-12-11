"""Consultas de solo lectura, optimizadas (sin N+1). Las vistas las usan para armar pantallas."""
from collections import Counter, defaultdict
from datetime import date

from django.db.models import Count, Q

from cuentas.roles import ADMIN, COORDINACION, PROFESOR, RECEPCION, es_profesor, rol_de

from .models import Asistencia, Categoria, Inscripcion, Participante, SesionAsistencia, Solicitud, Taller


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
    rol = rol_de(user)
    if rol == PROFESOR:
        propios = [t for t in talleres if t.docente_id == user.pk]
        activos_propios = [t for t in propios if not t.estado]
        tarjetas = [
            ("Mis talleres", len(propios), "talleres"),
            ("Inscripciones en mis talleres", sum(t.inscritos for t in propios), "talleres"),
            ("Cupos disponibles", sum(t.cupos for t in activos_propios), "talleres"),
        ]
        casi_llenos = sorted((t for t in activos_propios if t.cupos <= 2), key=lambda t: t.cupos)[:5]
    elif rol == COORDINACION:
        sin_docente = sum(1 for t in activos if not t.docente_id)
        tarjetas = [
            ("Talleres activos", len(activos), "talleres"),
            ("Talleres sin profesor", sin_docente, "talleres"),
            ("Cupos disponibles", sum(t.cupos for t in activos), "talleres"),
        ]
        casi_llenos = sorted((t for t in activos if t.cupos <= 2), key=lambda t: t.cupos)[:5]
    elif rol == RECEPCION:
        tarjetas = [
            ("Participantes activos", Participante.objects.filter(activo=True).count(), "participantes"),
            ("Cupos disponibles", sum(t.cupos for t in activos), "talleres"),
            ("Inscripciones activas", Inscripcion.objects.filter(estado=Inscripcion.ACTIVA).count(),
             "inscripciones"),
        ]
        casi_llenos = sorted((t for t in activos if t.cupos <= 2), key=lambda t: t.cupos)[:5]
    elif rol == ADMIN:
        total_asistencias = Asistencia.objects.count()
        presentes = Asistencia.objects.filter(presente=True).count()
        asistencia_media = f"{round(presentes / total_asistencias * 100)}%" if total_asistencias else "—"
        tarjetas = [
            ("Talleres activos", len(activos), "reportes"),
            ("Participantes activos", Participante.objects.filter(activo=True).count(), "reportes"),
            ("Cupos disponibles", sum(t.cupos for t in activos), "reportes"),
            ("Asistencia media", asistencia_media, "reportes"),
        ]
        casi_llenos = sorted((t for t in activos if t.cupos <= 2), key=lambda t: t.cupos)[:5]
    else:
        tarjetas, casi_llenos = [], []
    return {
        "tarjetas": [(etiqueta, n, v if v in vistas else None) for etiqueta, n, v in tarjetas],
        "mis_talleres": [t for t in talleres if t.docente_id == user.pk] if es_profesor(user) else [],
        "casi_llenos": casi_llenos,
        "recientes": list(Inscripcion.objects.select_related("participante", "taller")
                          .order_by("-fecha", "-id")[:5]) if "inscripciones" in vistas and rol == RECEPCION else [],
    }


# ------------------------------------------------------------------ participantes
def buscar_participantes(q="", estado="activos"):
    qs = Participante.objects.annotate(
        n=Count("inscripciones", filter=Q(inscripciones__estado=Inscripcion.ACTIVA))
    ).order_by("nombres", "id")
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
    return {"filas": filas, "pc_global": round(total_pr / total * 100) if total else None}


# ------------------------------------------------------------------ asistencia
def _iniciales(nombre: str) -> str:
    partes = [p for p in nombre.strip().split() if p]
    if len(partes) >= 2:
        return (partes[0][0] + partes[1][0]).upper()
    return partes[0][:2].upper() if partes else "?"


def resumen_asistencia(taller: Taller, fecha: date, umbral: int) -> dict:
    alumnos = [i.participante for i in taller.inscripciones.filter(
        estado=Inscripcion.ACTIVA).select_related("participante")]
    acumulado = defaultdict(lambda: [0, 0])
    del_dia = {}
    por_fecha = {}
    fechas_previas_set = set()
    registros = list(Asistencia.objects.filter(taller=taller).values_list(
        "participante_id", "presente", "estado", "fecha"))
    for pid, presente, estado, f in registros:
        est = estado or (Asistencia.PRESENTE if presente else Asistencia.FALTA)
        acumulado[pid][0] += presente
        acumulado[pid][1] += 1
        por_fecha[(pid, f)] = est
        if f == fecha:
            del_dia[pid] = est
        elif f < fecha:
            fechas_previas_set.add(f)
    ultimas_sesiones = sorted(fechas_previas_set)[-5:]
    filas = []
    for a in alumnos:
        pr, total = acumulado[a.pk]
        faltas = total - pr
        pc = round(pr / total * 100) if total else 0
        barra_cls = "bg-success" if pc >= 80 else ("bg-warning" if pc >= 50 else "bg-danger")
        estado_actual = del_dia.get(a.pk, Asistencia.PRESENTE)
        nivel = "danger" if faltas >= umbral else ("warning" if faltas >= max(umbral - 1, 1) else "")
        filas.append({
            "p": a,
            "iniciales": _iniciales(a.nombres),
            "marcado": estado_actual != Asistencia.FALTA,
            "estado_actual": estado_actual,
            "historial": [{"fecha": f, "estado": por_fecha.get((a.pk, f))} for f in ultimas_sesiones],
            "pr": pr, "total": total, "pc": pc, "barra_cls": barra_cls,
            "faltas": faltas, "nivel": nivel, "frecuente": total >= 2 and pc >= 80,
        })
    sesiones = len({f for _, _, _, f in registros})
    total_alumnos = len(filas)
    presentes_fecha = sum(1 for r in filas if r["marcado"])
    con_alerta = sum(1 for r in filas if r["nivel"])
    asistencia_promedio = f"{round(sum(r['pc'] for r in filas) / total_alumnos)}%" if (sesiones and total_alumnos) else "—"
    tema = SesionAsistencia.objects.filter(taller=taller, fecha=fecha).values_list("tema", flat=True).first() or ""
    return {
        "filas": filas, "ultimas_sesiones": ultimas_sesiones, "tema": tema,
        "guardada": bool(del_dia), "sesiones": sesiones,
        "total_alumnos": total_alumnos, "presentes_fecha": presentes_fecha,
        "con_alerta": con_alerta, "asistencia_promedio": asistencia_promedio,
    }


# ------------------------------------------------------------------ atención
def solicitudes(estado=""):
    qs = Solicitud.objects.select_related("participante", "taller", "tipo", "atendida_por")
    if estado == "pendientes":
        return qs.filter(atendida=False)
    if estado == "atendidas":
        return qs.filter(atendida=True)
    return qs


# ------------------------------------------------------------------ reportes
def reportes(*, desde=None, hasta=None, umbral_inasistencias=3) -> dict:
    talleres = list(Taller.objects.con_conteo().select_related("categoria"))
    inscripciones = Inscripcion.objects.all()
    if desde:
        inscripciones = inscripciones.filter(fecha__gte=desde)
    if hasta:
        inscripciones = inscripciones.filter(fecha__lte=hasta)
    fechas = inscripciones.values_list("fecha", flat=True)
    por_mes = Counter(f.strftime("%Y-%m") for f in fechas)
    inscripciones_por_taller = dict(inscripciones.values("taller_id").annotate(
        total=Count("id")).values_list("taller_id", "total"))
    for taller in talleres:
        taller.inscripciones_periodo = inscripciones_por_taller.get(taller.pk, 0)
    meses = sorted(por_mes)
    total_asis = Asistencia.objects.count()
    presentes = Asistencia.objects.filter(presente=True).count()
    n_ins = inscripciones.count()
    matriculados = Inscripcion.objects.filter(estado=Inscripcion.ACTIVA)
    attendance_by_workshop = defaultdict(lambda: {"sesiones": 0, "presentes": 0, "faltas": 0,
                                                   "con_inasistencias": 0, "frecuentes": 0})
    attendance = Asistencia.objects.values(
        "taller_id", "taller__nombre", "participante_id"
    ).annotate(sesiones=Count("id"), presentes=Count("id", filter=Q(presente=True)))
    for row in attendance:
        stats = attendance_by_workshop[row["taller_id"]]
        faltas = row["sesiones"] - row["presentes"]
        stats["sesiones"] += row["sesiones"]
        stats["presentes"] += row["presentes"]
        stats["faltas"] += faltas
        stats["con_inasistencias"] += faltas >= umbral_inasistencias
        stats["frecuentes"] += row["sesiones"] >= 2 and row["presentes"] / row["sesiones"] >= 0.8
    attendance_rows = []
    sesiones_por_taller = dict(Asistencia.objects.values("taller_id").annotate(
        sesiones=Count("fecha", distinct=True)).values_list("taller_id", "sesiones"))
    for taller in talleres:
        stats = attendance_by_workshop[taller.pk]
        sessions = sesiones_por_taller.get(taller.pk, 0)
        attendance_rows.append({
            "taller": taller, "sesiones": sessions, "presentes": stats["presentes"],
            "faltas": stats["faltas"], "con_inasistencias": stats["con_inasistencias"],
            "frecuentes": stats["frecuentes"],
            "porcentaje": round(stats["presentes"] / stats["sesiones"] * 100) if stats["sesiones"] else None,
        })
    kpis = [
        ("Participantes activos", Participante.objects.filter(activo=True).count()),
        ("Matriculados actuales", matriculados.values("participante").distinct().count()),
        ("Inscripciones del período", n_ins),
        ("Canceladas del período", inscripciones.filter(estado=Inscripcion.CANCELADA).count()),
        ("Cupos libres", sum(t.cupos for t in talleres if not t.estado)),
        ("Talleres llenos", sum(1 for t in talleres if t.estado_visible == "lleno")),
        ("Asistencia media", f"{round(presentes / total_asis * 100)}%" if total_asis else "—"),
    ]
    top = sorted(talleres, key=lambda t: (-t.inscripciones_periodo, t.nombre.casefold()))
    por_cat = Counter()
    for t in talleres:
        por_cat[t.categoria_id] += t.inscritos
    cats = [c for c in Categoria.objects.all() if por_cat[c.pk]]
    return {
        "kpis": kpis, "top": top, "asistencia_por_taller": attendance_rows,
        "datos": {
            "talleres": [t.nombre for t in talleres], "inscritos": [t.inscritos for t in talleres],
            "capacidad": [t.capacidad for t in talleres],
            "meses": meses, "matriculas": [por_mes[m] for m in meses],
            "categorias": [c.nombre for c in cats], "por_categoria": [por_cat[c.pk] for c in cats],
            "colores": [c.color for c in cats],
        },
    }
