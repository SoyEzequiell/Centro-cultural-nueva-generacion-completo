from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import Categoria, Taller
from cuentas.roles import ADMIN, RECEPCION

from .models import Configuracion

User = get_user_model()
CLAVE = "ClaveSegura#2026"


class GestionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("admin", password=CLAVE, first_name="Admin")
        cls.admin.groups.add(Group.objects.get(name=ADMIN))
        cls.recepcion = User.objects.create_user("rec", password=CLAVE)
        cls.recepcion.groups.add(Group.objects.get(name=RECEPCION))

    def setUp(self):
        self.client.force_login(self.admin)

    def test_pantallas(self):
        for nombre in ("gestion_marca", "gestion_catalogos", "gestion_reglas", "gestion_usuarios", "gestion_accesos"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)

    def test_solo_admin(self):
        self.client.force_login(self.recepcion)
        self.assertEqual(self.client.get(reverse("gestion_marca")).status_code, 403)

    def test_cambiar_marca_y_color(self):
        datos = {"nombre": "Casa de la Cultura", "subtitulo": "Lima", "eslogan": "Hola", "color_primario": "#AA0000",
                 "color_acento": "#00aa00", "tema_predeterminado": "oscuro"}
        self.client.post(reverse("gestion_marca"), datos)
        cfg = Configuracion.actual()
        self.assertEqual((cfg.nombre, cfg.color_primario, cfg.actualizado_por), ("Casa de la Cultura", "#aa0000", self.admin))
        r = self.client.get(reverse("inicio"))
        self.assertContains(r, "Casa de la Cultura")
        self.assertContains(r, "--cc-primario:#aa0000")

    def test_color_invalido_no_rompe_la_pagina(self):
        r = self.client.post(reverse("gestion_marca"), {"nombre": "X", "subtitulo": "Y", "color_primario": "rojo",
                                                        "color_acento": "#000000", "tema_predeterminado": "auto"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "#RRGGBB")
        self.assertEqual(Configuracion.actual().color_primario, "#012963")

    def test_subir_logo(self):
        from PIL import Image
        import tempfile
        buf = BytesIO()
        Image.new("RGB", (10, 10), "red").save(buf, "PNG")
        logo = SimpleUploadedFile("logo.png", buf.getvalue(), content_type="image/png")
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            self.client.post(reverse("gestion_marca"), {
                "nombre": "X", "subtitulo": "Y", "color_primario": "#000000", "color_acento": "#000000",
                "tema_predeterminado": "auto", "logo_claro": logo})
            self.assertTrue(Configuracion.actual().logo_claro.name.startswith("marca/"))

    def test_reglas_validan_edades(self):
        r = self.client.post(reverse("gestion_reglas"), {
            "umbral_inasistencias": 3, "edad_minima": 50, "edad_maxima": 10, "max_talleres_por_participante": 0,
            "login_intentos_max": 5, "login_bloqueo_minutos": 5})
        self.assertContains(r, "mayor o igual")

    def test_categoria_en_uso_no_se_elimina(self):
        cat = Categoria.objects.get(nombre="Música")
        Taller.objects.create(nombre="Coro", categoria=cat, profesor="P", horario="Sáb", capacidad=5)
        self.client.post(reverse("gestion_catalogo_eliminar", args=["categoria", cat.pk]))
        self.assertTrue(Categoria.objects.filter(pk=cat.pk).exists())

    def test_crear_categoria(self):
        self.client.post(reverse("gestion_categoria_nueva"), {"cat-nombre": "Literatura", "cat-color": "#123456",
                                                              "cat-orden": 9, "cat-activa": "on"})
        self.assertTrue(Categoria.objects.filter(nombre="Literatura", color="#123456").exists())

    def test_crear_usuario_con_correo(self):
        self.client.post(reverse("gestion_usuarios"), {"username": "Juan.Perez", "first_name": "Juan", "last_name": "Pérez",
                                                       "email": "Juan@Centro.pe", "rol": RECEPCION, "password": CLAVE})
        u = User.objects.get(username="juan.perez")
        self.assertEqual((u.email, u.groups.get().name), ("juan@centro.pe", RECEPCION))

    def test_no_quedarse_sin_admin(self):
        self.client.post(reverse("gestion_usuario", args=[self.admin.pk]), {
            "first_name": "Admin", "last_name": "", "email": "", "rol": RECEPCION})
        self.assertEqual(self.admin.groups.get().name, ADMIN)
        self.client.post(reverse("gestion_usuario_activar", args=[self.admin.pk]))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_cambiar_rol_y_desactivar_otro(self):
        self.client.post(reverse("gestion_usuario", args=[self.recepcion.pk]), {
            "first_name": "Rec", "last_name": "", "email": "rec@centro.pe", "rol": ADMIN})
        self.assertEqual(self.recepcion.groups.get().name, ADMIN)
        self.client.post(reverse("gestion_usuario_activar", args=[self.recepcion.pk]))
        self.recepcion.refresh_from_db()
        self.assertFalse(self.recepcion.is_active)

    def test_restablecer_clave_valida(self):
        self.client.post(reverse("gestion_usuario_clave", args=[self.recepcion.pk]), {"password": "123"})
        self.recepcion.refresh_from_db()
        self.assertTrue(self.recepcion.check_password(CLAVE))

    def test_configuracion_unica(self):
        Configuracion.actual()
        Configuracion(nombre="otra").save()
        self.assertEqual(Configuracion.objects.count(), 1)
