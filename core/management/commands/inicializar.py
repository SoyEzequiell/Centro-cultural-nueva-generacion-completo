import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from cuentas.roles import ADMIN, ROLES


class Command(BaseCommand):
    help = "Crea los 4 roles y, si existen ADMIN_USER y ADMIN_PASSWORD, el administrador inicial."

    def handle(self, *a, **kw):
        for r in ROLES:
            Group.objects.get_or_create(name=r)
        User = get_user_model()
        u, p = os.environ.get("ADMIN_USER"), os.environ.get("ADMIN_PASSWORD")
        if u and p and not User.objects.filter(username=u).exists():
            adm = User.objects.create_user(u, password=p, first_name="Administrador")
            adm.groups.add(Group.objects.get(name=ADMIN))
            self.stdout.write(f"Administrador '{u}' creado.")
        self.stdout.write(self.style.SUCCESS("Roles listos."))
