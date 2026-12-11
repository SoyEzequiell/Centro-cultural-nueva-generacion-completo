from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from gestion.models import Configuracion

from .google import resolver_usuario_google
from .models import IntentoAcceso
from .roles import ADMIN, COORDINACION, PROFESOR, rol_de
from .seguridad import ip_cliente

User = get_user_model()
CLAVE = "ClaveSegura#2026"


class LoginTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.u = User.objects.create_user("ana", email="ana@centro.pe", password=CLAVE, first_name="Ana")
        cls.u.groups.add(Group.objects.get(name=ADMIN))

    def test_roles_creados_al_migrar(self):
        self.assertTrue({ADMIN, COORDINACION, PROFESOR} <= set(Group.objects.values_list("name", flat=True)))

    def test_login_correcto(self):
        r = self.client.post(reverse("login"), {"username": "ana", "password": CLAVE})
        self.assertRedirects(r, reverse("inicio"))
        self.assertContains(self.client.get(reverse("inicio")), "Talleres activos")
        cuenta = self.client.get(reverse("mi_cuenta"))
        self.assertIn("Mi cuenta", cuenta.content.decode().split("</header>", 1)[0])

    def test_login_no_muestra_la_cabecera_publica(self):
        response = self.client.get(reverse("login"))
        self.assertNotContains(response, "public-header")
        self.assertNotContains(response, "cc-header")
        self.assertContains(response, 'src="/static/core/img/logo-nueva-generacion.png"')

    def test_usuario_sin_rol_no_puede_entrar_al_sistema_del_personal(self):
        User.objects.create_user("externo", password=CLAVE)
        response = self.client.post(reverse("login"), {"username": "externo", "password": CLAVE})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Usuario o contraseña incorrectos.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_incorrecto_registra_intento(self):
        r = self.client.post(reverse("login"), {"username": "ana", "password": "mal"})
        self.assertContains(r, "incorrectos")
        self.assertEqual(IntentoAcceso.objects.filter(exitoso=False).count(), 1)

    def test_bloqueo_tras_intentos_fallidos(self):
        for _ in range(Configuracion.actual().login_intentos_max):
            self.client.post(reverse("login"), {"username": "ana", "password": "mal"})
        r = self.client.post(reverse("login"), {"username": "ana", "password": CLAVE})
        self.assertEqual(r.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_por_post(self):
        self.client.force_login(self.u)
        self.client.post(reverse("logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_recuperar_clave_envia_correo(self):
        self.client.post(reverse("password_reset"), {"email": "ana@centro.pe"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/recuperar/", mail.outbox[0].body)

    def test_recuperar_clave_desactivada(self):
        cfg = Configuracion.actual()
        cfg.permitir_recuperar_clave = False
        cfg.save()
        self.assertEqual(self.client.get(reverse("password_reset")).status_code, 403)


class RolesTests(TestCase):
    def test_varios_grupos_gana_el_de_mas_permisos(self):
        u = User.objects.create_user("x", password=CLAVE)
        u.groups.add(Group.objects.get(name=PROFESOR), Group.objects.get(name=COORDINACION))
        self.assertEqual(rol_de(u), COORDINACION)


class IpTests(TestCase):
    class R:
        def __init__(self, meta):
            self.META = meta

    @override_settings(PROXY_CONFIABLE=False)
    def test_sin_proxy_ignora_x_forwarded_for(self):
        self.assertEqual(ip_cliente(self.R({"REMOTE_ADDR": "10.0.0.1", "HTTP_X_FORWARDED_FOR": "1.2.3.4"})), "10.0.0.1")

    @override_settings(PROXY_CONFIABLE=True, PROXY_SALTOS=1)
    def test_con_proxy_toma_la_ip_que_agrego_el_proxy(self):
        r = self.R({"REMOTE_ADDR": "10.0.0.1", "HTTP_X_FORWARDED_FOR": "6.6.6.6, 200.1.1.1"})
        self.assertEqual(ip_cliente(r), "200.1.1.1")


class GooglePoliticaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cfg = Configuracion.actual()
        cls.ana = User.objects.create_user("ana", email="Ana@Centro.pe", password=CLAVE)

    def test_correo_registrado_entra(self):
        self.assertEqual(resolver_usuario_google([("ana@centro.pe", True)], None, self.cfg), (self.ana, None))

    def test_correo_no_verificado(self):
        u, err = resolver_usuario_google([("ana@centro.pe", False)], None, self.cfg)
        self.assertIsNone(u)
        self.assertIn("confirmó", err)

    def test_correo_desconocido_no_crea_cuenta(self):
        u, err = resolver_usuario_google([("otro@gmail.com", True)], None, self.cfg)
        self.assertIsNone(u)
        self.assertIn("no está registrado", err)
        self.assertEqual(User.objects.count(), 1)

    def test_usuario_inactivo(self):
        User.objects.filter(pk=self.ana.pk).update(is_active=False)
        u, err = resolver_usuario_google([("ana@centro.pe", True)], None, self.cfg)
        self.assertIsNone(u)
        self.assertIn("desactivada", err)

    def test_dominio_y_desactivado(self):
        self.cfg.google_dominio = "otro.pe"
        self.assertIn("dominio", resolver_usuario_google([("ana@centro.pe", True)], None, self.cfg)[1])
        self.cfg.google_dominio, self.cfg.google_login_activo = "", False
        self.assertIn("desactivado", resolver_usuario_google([("ana@centro.pe", True)], None, self.cfg)[1])

    @override_settings(GOOGLE_HABILITADO=True)
    def test_boton_google_en_login(self):
        from django.conf import settings
        if not settings.ALLAUTH_INSTALADO:
            self.skipTest("django-allauth no instalado")
        self.assertContains(self.client.get(reverse("login")), "Entrar con Google")

    @override_settings(GOOGLE_HABILITADO=False)
    def test_sin_credenciales_no_hay_boton(self):
        self.assertNotContains(self.client.get(reverse("login")), "Entrar con Google")
