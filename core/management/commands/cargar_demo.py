import json
from datetime import date
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import Asistencia, Categoria, Inscripcion, Participante, Solicitud, Taller, TipoSolicitud
from cuentas.roles import ADMIN, COORDINACION, PROFESOR, RECEPCION

DEMO_USUARIOS = [  # usuario, nombre, rol, clave
    ("admin", "Administrador", ADMIN, "Admin123!"),
    ("recepcion", "Recepción", RECEPCION, "Recepcion123!"),
    ("profesor", "Profesor", PROFESOR, "Profesor123!"),
    ("coordinacion", "Coordinación", COORDINACION, "Coordina123!"),
]
DEMO_TALLERES_PROFESOR = ["Guitarra inicial", "Danza folclórica", "Coro infantil"]
TIPOS = {"Petición": (False, False), "Cambio de horario": (False, True), "Cancelación": (True, True)}


class Command(BaseCommand):
    help = "Carga datos y usuarios de DEMOSTRACIÓN (no usar en producción)."

    @transaction.atomic
    def handle(self, *a, **kw):
        call_command("inicializar", verbosity=0)
        User = get_user_model()
        for username, nombre, rol, clave in DEMO_USUARIOS:
            u, nuevo = User.objects.get_or_create(username=username, defaults={"first_name": nombre})
            if nuevo:
                u.set_password(clave)
                u.save()
                u.groups.add(Group.objects.get(name=rol))

        if Taller.objects.exists():
            self.stdout.write("Ya hay talleres; no se vuelven a importar los datos de ejemplo.")
            self._asignar_docente()
            return

        d = json.loads((Path(__file__).parent / "datos_demo.json").read_text(encoding="utf-8"))
        T, P = {}, {}
        for t in d["talleres"]:
            cat, _ = Categoria.objects.get_or_create(nombre=t["categoria"])
            T[t["id"]] = Taller.objects.create(
                nombre=t["nombre"], categoria=cat, profesor=t["profesor"], horario=t["horario"],
                capacidad=t["capacidad"], estado=t.get("estado", ""))
        for p in d["participantes"]:
            P[p["id"]] = Participante.objects.create(
                nombres=p["nombres"], edad=p["edad"], telefono=p["telefono"], correo=p["correo"],
                emergencia=p["emergencia"])
        Inscripcion.objects.bulk_create([
            Inscripcion(participante=P[i["pid"]], taller=T[i["tid"]], fecha=date.fromisoformat(i["fecha"]))
            for i in d["inscripciones"]])
        Asistencia.objects.bulk_create([
            Asistencia(taller=T[x["tid"]], participante=P[x["pid"]], fecha=date.fromisoformat(x["fecha"]),
                       presente=x["presente"]) for x in d["asistencia"]])
        for s in d["solicitudes"]:
            libera, requiere = TIPOS.get(s["tipo"], (False, False))
            tipo, _ = TipoSolicitud.objects.get_or_create(
                nombre=s["tipo"], defaults={"libera_cupo": libera, "requiere_taller": requiere})
            Solicitud.objects.create(
                participante=P[s["pid"]], tipo=tipo, taller=T.get(s["tid"]), detalle=s["detalle"],
                atendida=s["estado"] == "Atendida", fecha=date.fromisoformat(s["fecha"]))
        self._asignar_docente()
        self.stdout.write(self.style.SUCCESS("Datos de demostración cargados."))
        self.stdout.write("Entra en http://127.0.0.1:8000 con admin / Admin123!")

    def _asignar_docente(self):
        """El usuario demo 'profesor' dicta tres talleres (si ninguno tiene docente todavía)."""
        prof = get_user_model().objects.filter(username="profesor").first()
        if prof and not Taller.objects.filter(docente__isnull=False).exists():
            Taller.objects.filter(nombre__in=DEMO_TALLERES_PROFESOR).update(docente=prof)
