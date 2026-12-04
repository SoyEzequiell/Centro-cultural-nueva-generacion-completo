import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from cuentas.roles import ADMIN, ROLES


class Command(BaseCommand):
    help = ("Crea los 4 roles y el administrador inicial a partir de ADMIN_USER y ADMIN_PASSWORD. "
            "Si el usuario ya existe, se asegura de que esté activo y sea Administración. "
            "Con ADMIN_FORZAR_CLAVE=1 además le vuelve a poner la contraseña de ADMIN_PASSWORD.")

    def handle(self, *a, **kw):
        for r in ROLES:
            Group.objects.get_or_create(name=r)
        self.stdout.write("Roles listos.")

        u = (os.environ.get("ADMIN_USER") or "").strip()
        p = os.environ.get("ADMIN_PASSWORD") or ""
        if not u or not p:
            self.stdout.write(self.style.WARNING(
                "AVISO: faltan ADMIN_USER y/o ADMIN_PASSWORD en las variables de entorno; "
                "no se creó ningún administrador. En Render agrégalas en Environment."))
            return

        User = get_user_model()
        adm, creado = User.objects.get_or_create(username=u, defaults={"first_name": "Administrador"})
        forzar = os.environ.get("ADMIN_FORZAR_CLAVE", "").strip().lower() in ("1", "true", "si", "sí", "yes")
        if creado or forzar:
            adm.set_password(p)
        adm.is_active = True
        adm.save()
        adm.groups.add(Group.objects.get(name=ADMIN))
        if creado:
            self.stdout.write(self.style.SUCCESS(f"Administrador '{u}' creado."))
        else:
            self.stdout.write(f"Administrador '{u}' ya existía: activo y con rol Administración"
                              + (" (contraseña restablecida)." if forzar else "."))
        n = User.objects.count()
        self.stdout.write(f"Usuarios en la base de datos: {n}")
