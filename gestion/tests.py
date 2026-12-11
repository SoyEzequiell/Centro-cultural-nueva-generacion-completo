from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from cuentas.roles import ADMIN, COORDINACION, PROFESOR, RECEPCION

from .models import Configuracion

User = get_user_model()
CLAVE = "ClaveSegura#2026"


class GestionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuarios = []
        for i, rol in enumerate((ADMIN, COORDINACION, RECEPCION, PROFESOR)):
            usuario = User.objects.create_user(f"usuario{i}", password=CLAVE)
            usuario.groups.add(Group.objects.get(name=rol))
            cls.usuarios.append(usuario)

    def test_roles_del_caso_no_pueden_abrir_gestion(self):
        rutas = (
            ("gestion", ()), ("gestion_marca", ()), ("gestion_catalogos", ()),
            ("gestion_categoria_nueva", ()), ("gestion_categoria", (1,)),
            ("gestion_tipo_nuevo", ()), ("gestion_tipo", (1,)),
            ("gestion_catalogo_eliminar", ("categoria", 1)), ("gestion_reglas", ()),
            ("gestion_usuarios", ()), ("gestion_usuario", (1,)),
            ("gestion_usuario_activar", (1,)), ("gestion_usuario_clave", (1,)),
            ("gestion_usuario_desvincular", (1,)), ("gestion_accesos", ()),
        )
        for usuario in self.usuarios:
            self.client.force_login(usuario)
            for nombre, args in rutas:
                self.assertEqual(self.client.get(reverse(nombre, args=args)).status_code, 403,
                                 f"{usuario} → {nombre}")

    def test_roles_del_caso_no_pueden_modificar_ajustes_ni_usuarios(self):
        for usuario in self.usuarios:
            self.client.force_login(usuario)
            respuesta = self.client.post(reverse("gestion_marca"), {
                "nombre": "Nombre no autorizado", "color_primario": "#AA0000",
            })
            self.assertEqual(respuesta.status_code, 403)
            respuesta = self.client.post(reverse("gestion_usuarios"), {
                "username": "nuevo", "first_name": "Nuevo", "rol": RECEPCION, "password": CLAVE,
            })
            self.assertEqual(respuesta.status_code, 403)
            self.assertFalse(User.objects.filter(username="nuevo").exists())
        self.assertNotEqual(Configuracion.actual().nombre, "Nombre no autorizado")

    def test_configuracion_unica(self):
        Configuracion.actual()
        Configuracion(nombre="otra").save()
        self.assertEqual(Configuracion.objects.count(), 1)
