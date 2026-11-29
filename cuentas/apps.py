from django.apps import AppConfig
from django.db.models.signals import post_migrate


def crear_roles(sender, **kwargs):
    """Garantiza que los grupos de rol existan después de cada `migrate`."""
    from django.contrib.auth.models import Group

    from .roles import ROLES
    for nombre in ROLES:
        Group.objects.get_or_create(name=nombre)


class CuentasConfig(AppConfig):
    name = "cuentas"
    verbose_name = "Cuentas y accesos"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        post_migrate.connect(crear_roles, sender=self)
