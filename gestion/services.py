"""Reglas de gestión de usuarios: nunca dejar el sistema sin administradores activos."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q

from core.services import ReglaNegocio
from cuentas.roles import ADMIN, rol_de

User = get_user_model()


def _otros_admins_activos(excluir) -> int:
    return (User.objects.filter(is_active=True).filter(Q(is_superuser=True) | Q(groups__name=ADMIN))
            .exclude(pk=excluir.pk).distinct().count())


def _validar_cambio(usuario, *, nuevo_rol: str, nuevo_activo: bool, actor) -> None:
    era_admin = usuario.is_active and rol_de(usuario) == ADMIN
    sera_admin = nuevo_activo and (usuario.is_superuser or nuevo_rol == ADMIN)
    if usuario == actor and not sera_admin:
        raise ReglaNegocio("No puedes quitarte a ti mismo el acceso de Administración.")
    if era_admin and not sera_admin and _otros_admins_activos(usuario) == 0:
        raise ReglaNegocio("Debe quedar al menos un administrador activo.")


@transaction.atomic
def crear_usuario(datos: dict):
    u = User.objects.create_user(datos["username"], email=datos.get("email", ""), password=datos["password"],
                                 first_name=datos["first_name"], last_name=datos.get("last_name", ""))
    u.groups.set([Group.objects.get_or_create(name=datos["rol"])[0]])
    return u


@transaction.atomic
def actualizar_usuario(usuario, datos: dict, actor):
    nuevo_rol = ADMIN if usuario.is_superuser else datos["rol"]
    _validar_cambio(usuario, nuevo_rol=nuevo_rol, nuevo_activo=usuario.is_active, actor=actor)
    usuario.first_name, usuario.last_name = datos["first_name"], datos.get("last_name", "")
    usuario.email = datos.get("email", "")
    usuario.save(update_fields=["first_name", "last_name", "email"])
    if not usuario.is_superuser:
        usuario.groups.set([Group.objects.get_or_create(name=nuevo_rol)[0]])
    return usuario


@transaction.atomic
def alternar_activo(usuario, actor) -> bool:
    nuevo = not usuario.is_active
    _validar_cambio(usuario, nuevo_rol=rol_de(usuario), nuevo_activo=nuevo, actor=actor)
    usuario.is_active = nuevo
    usuario.save(update_fields=["is_active"])
    return nuevo


def restablecer_clave(usuario, clave: str) -> None:
    try:
        validate_password(clave, usuario)
    except ValidationError as e:
        raise ReglaNegocio(" ".join(e.messages))
    usuario.set_password(clave)
    usuario.save(update_fields=["password"])


def desvincular_google(usuario) -> int:
    if not hasattr(usuario, "socialaccount_set"):
        return 0
    n, _ = usuario.socialaccount_set.filter(provider="google").delete()
    return n
