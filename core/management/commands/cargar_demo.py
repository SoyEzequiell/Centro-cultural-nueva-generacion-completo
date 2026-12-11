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

DEMO_USUARIOS = [  # usuario, nombre, apellido, rol, clave
    ("admin", "Administrador", "", ADMIN, "12345678"),
    ("pnavarro", "Patricia", "Navarro", RECEPCION, "12345678"),
    ("gmorales", "Gabriel", "Morales", COORDINACION, "12345678"),
    ("mrios", "Martín", "Ríos", PROFESOR, "12345678"),
    ("lparedes", "Laura", "Paredes", PROFESOR, "12345678"),
    ("cvega", "Camila", "Vega", PROFESOR, "12345678"),
    ("rsoto", "Rodrigo", "Soto", PROFESOR, "12345678"),
    ("aluna", "Andrea", "Luna", PROFESOR, "12345678"),
]
DEMO_DOCENTES = {
    "Guitarra": "mrios",
    "Acuarela": "lparedes",
    "Marinera": "cvega",
    "Clown": "rsoto",
    "Comprensión lectora": "aluna",
}
TIPOS = {"Petición": (False, False), "Cambio de horario": (False, True), "Cancelación": (True, True)}


class Command(BaseCommand):
    help = "Carga datos y usuarios de DEMOSTRACIÓN (no usar en producción)."

    @transaction.atomic
    def handle(self, *a, **kw):
        call_command("inicializar", verbosity=0)
        Categoria.objects.filter(nombre="Arte", talleres__isnull=True).delete()
        User = get_user_model()
        grupos_roles = Group.objects.filter(name__in={rol for _, _, _, rol, _ in DEMO_USUARIOS})
        credenciales_creadas = []
        for username, first_name, last_name, rol, clave in DEMO_USUARIOS:
            u, nuevo = User.objects.get_or_create(
                username=username, defaults={"first_name": first_name, "last_name": last_name})
            if nuevo:
                u.set_password(clave)
                credenciales_creadas.append((username, clave))
            else:
                u.first_name = first_name
                u.last_name = last_name
            u.is_active = True
            u.save()
            u.groups.remove(*grupos_roles.exclude(name=rol))
            u.groups.add(Group.objects.get(name=rol))

        self.stdout.write("Entra en http://127.0.0.1:8000.")
        if credenciales_creadas:
            self.stdout.write("Credenciales de las cuentas recién creadas:")
            for username, clave in credenciales_creadas:
                self.stdout.write(f"  {username} / {clave}")
        else:
            self.stdout.write("Las cuentas demo ya existían; sus contraseñas se conservaron.")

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
                capacidad=t["capacidad"], estado=t.get("estado", ""), imagen=t.get("imagen", ""))
        for p in d["participantes"]:
            P[p["id"]] = Participante.objects.create(
                nombres=p["nombres"], edad=p["edad"], telefono=p["telefono"], correo=p["correo"],
                emergencia=p["emergencia"])
        Inscripcion.objects.bulk_create([
            Inscripcion(participante=P[i["pid"]], taller=T[i["tid"]], fecha=date.fromisoformat(i["fecha"]))
            for i in d["inscripciones"]])
        Asistencia.objects.bulk_create([
            Asistencia(taller=T[x["tid"]], participante=P[x["pid"]], fecha=date.fromisoformat(x["fecha"]),
                       presente=x["presente"], estado=Asistencia.PRESENTE if x["presente"] else Asistencia.FALTA)
            for x in d["asistencia"]])
        for s in d["solicitudes"]:
            libera, requiere = TIPOS.get(s["tipo"], (False, False))
            tipo, _ = TipoSolicitud.objects.get_or_create(
                nombre=s["tipo"], defaults={"libera_cupo": libera, "requiere_taller": requiere})
            Solicitud.objects.create(
                participante=P[s["pid"]], tipo=tipo, taller=T.get(s["tid"]), detalle=s["detalle"],
                atendida=s["estado"] == "Atendida", fecha=date.fromisoformat(s["fecha"]))
        self._asignar_docente()
        self.stdout.write(self.style.SUCCESS("Datos de demostración cargados."))

    def _asignar_docente(self):
        """Asigna cada taller de muestra a su profesor correspondiente si aún no tiene docente."""
        docentes = {u.username: u for u in get_user_model().objects.filter(username__in=DEMO_DOCENTES.values())}
        for taller_nombre, username in DEMO_DOCENTES.items():
            docente = docentes.get(username)
            if docente:
                Taller.objects.filter(nombre=taller_nombre, docente__isnull=True).update(docente=docente)
