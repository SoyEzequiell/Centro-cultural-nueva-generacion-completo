from datetime import date, timedelta
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from cuentas.roles import ADMIN, COORDINACION, PROFESOR, RECEPCION
from gestion.models import Configuracion

from .exports import celda_segura
from . import selectors
from .models import Asistencia, Categoria, Inscripcion, Participante, SesionAsistencia, Solicitud, Taller, TipoSolicitud
from .services import ReglaNegocio
from .services import inscripciones as srv_ins

User = get_user_model()
CLAVE = "ClaveSegura#2026"


def crear_usuario(username, rol, **extra):
    u = User.objects.create_user(username, password=CLAVE, first_name=username.title(), **extra)
    u.groups.add(Group.objects.get(name=rol))
    return u


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = crear_usuario("admin", ADMIN)
        cls.recepcion = crear_usuario("recepcion", RECEPCION)
        cls.profesor = crear_usuario("profesor", PROFESOR)
        cls.coordinacion = crear_usuario("coordinacion", COORDINACION)
        cls.musica = Categoria.objects.get(nombre="Música")  # creada por la migración de datos
        cls.teatro = Categoria.objects.get(nombre="Teatro")
        cls.taller = Taller.objects.create(
            nombre="Guitarra", categoria=cls.musica, profesor="M. Ríos",
            horario="Lun 5 pm", capacidad=2, docente=cls.profesor,
            imagen="talleres/guitarra.png")
        cls.otro = Taller.objects.create(nombre="Teatro", categoria=cls.teatro, profesor="R. Soto",
                                         horario="Jue 5 pm", capacidad=5)
        cls.p = [Participante.objects.create(nombres=f"Alumno {i}", edad=15, telefono="987654321",
                                             correo=f"a{i}@correo.com", emergencia="Mamá 912345678")
                 for i in range(3)]
        cls.cancelacion = TipoSolicitud.objects.get(nombre="Cancelación")


class MigracionDatosTests(Base):
    def test_catalogos_iniciales(self):
        self.assertTrue(self.cancelacion.libera_cupo)
        self.assertEqual(set(Categoria.objects.values_list("nombre", flat=True)) >= {"Música", "Danza", "Teatro", "Arte"}, True)


class PortalPublicoTests(Base):
    def test_portal_publico_se_muestra_sin_iniciar_sesion(self):
        response = self.client.get(reverse("publico_inicio"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nosotros")
        self.assertContains(response, "<h2>Nosotros</h2>", html=True)
        self.assertContains(response, "<h2>Talleres</h2>", html=True)
        self.assertContains(response, "<h2>Inscríbete</h2>", html=True)
        self.assertContains(response, "Nuestra Misión")
        self.assertContains(response, "Nuestra Visión")
        self.assertContains(response, "Inclusión")
        self.assertContains(response, "Aprendizaje Práctico")
        self.assertContains(response, "Comunidad")
        self.assertContains(response, "Explorar talleres")
        self.assertContains(response, "<h2>Talleres</h2>", html=True)
        self.assertContains(response, '/static/core/img/talleres/guitarra.png')
        self.assertContains(response, 'class="section-card"')
        self.assertContains(response, "<h2>Inscríbete</h2>", html=True)
        self.assertContains(response, "Inscripciones presenciales en nuestra sede.")
        self.assertContains(response, "+51 999 888 777")
        self.assertContains(response, "Todos los derechos reservados.")
        self.assertContains(response, "public-header")
        self.assertContains(response, "public-footer")
        self.assertContains(response, "data-carousel")
        self.assertContains(response, 'class="hero-carousel-section"')
        self.assertContains(response, "data-carousel-prev")
        self.assertContains(response, "data-carousel-next")
        self.assertContains(response, 'data-carousel-to="0"')
        self.assertContains(response, 'src="/static/core/img/carruseles/carrusel-1.png"')
        self.assertNotContains(response, 'class="hero-copy"')
        self.assertNotContains(response, "Un lugar para descubrir lo que puedes crear.")
        self.assertNotContains(response, ">Imagen 1<")
        self.assertContains(response, 'src="/static/core/img/logo-nueva-generacion.png"')
        self.assertContains(response, "<strong>Centro Cultural</strong>")
        self.assertContains(response, "<small>Nueva Generación</small>")
        for section in ("inicio", "nosotros", "talleres", "inscribete"):
            self.assertContains(response, f'href="#{section}"')
            self.assertContains(response, f'id="{section}"')
        self.assertNotContains(response, "http://127.0.0.1:8000")
        self.assertNotContains(response, "Iniciar sesión")
        self.assertNotContains(response, "name=\"participante\"")

    def test_portal_publico_lista_talleres_activos_y_sus_cupos(self):
        self.otro.estado = Taller.CANCELADO
        self.otro.save(update_fields=["estado"])
        self.client.force_login(self.recepcion)
        response = self.client.get(reverse("publico_inicio"))
        self.assertContains(response, self.taller.nombre)
        self.assertContains(response, "Lun 5 pm")
        self.assertNotContains(response, self.otro.nombre)

    def test_tarjetas_publicas_muestran_texto_de_inscripcion(self):
        response = self.client.get(reverse("publico_inicio"))
        self.assertContains(response, "Inscríbete")
        self.assertNotContains(response, "Cómo inscribirme")


class PermisosTests(Base):
    def test_requiere_login(self):
        r = self.client.get(reverse("talleres"))
        self.assertRedirects(r, reverse("login") + "?next=" + reverse("talleres"))

    def test_coordinacion_puede_subir_imagen_al_crear_taller(self):
        imagen = SimpleUploadedFile(
            "taller.gif",
            b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!"
            b"\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00"
            b"\x00\x02\x02D\x01\x00;",
            content_type="image/gif",
        )
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            self.client.force_login(self.coordinacion)
            response = self.client.post(reverse("taller_nuevo"), {
                "nombre": "Fotografía",
                "categoria": self.musica.pk,
                "profesor": "P. López",
                "horario": "Vie 4 pm",
                "capacidad": 10,
                "estado": "",
                "imagen": imagen,
            })
            self.assertRedirects(response, reverse("talleres"))
            taller = Taller.objects.get(nombre="Fotografía")
            self.assertTrue(taller.imagen)
            public_response = self.client.get(reverse("publico_inicio"))
            self.assertContains(public_response, taller.imagen.url)

    def test_matriz_de_acceso(self):
        casos = {
            self.recepcion: {"talleres": 200, "participantes": 200, "inscripciones": 200, "atencion": 403,
                             "reportes": 403, "asistencia": 403, "profesores": 403, "gestion_marca": 403},
            self.profesor: {"talleres": 200, "asistencia": 200, "inscripciones": 200, "participantes": 403,
                            "atencion": 403, "profesores": 403, "reportes": 403},
            self.coordinacion: {"talleres": 200, "taller_nuevo": 200, "profesores": 403,
                                "asistencia": 403, "atencion": 403, "reportes": 403,
                                "participantes": 403, "gestion_marca": 403},
            self.admin: {"reportes": 200, "talleres": 403, "taller_nuevo": 403, "participantes": 403,
                         "inscripciones": 403, "asistencia": 403, "atencion": 403, "profesores": 403,
                         "gestion_marca": 403},
        }
        for usuario, vistas in casos.items():
            self.client.force_login(usuario)
            for nombre, esperado in vistas.items():
                self.assertEqual(self.client.get(reverse(nombre)).status_code, esperado, f"{usuario} → {nombre}")

    def test_menu_de_cada_rol_se_ajusta_al_caso_06(self):
        self.client.force_login(self.coordinacion)
        r = self.client.get(reverse("inicio"))
        self.assertEqual([etiqueta for _, etiqueta in r.context["menu"]], ["Resumen de talleres", "Talleres"])
        self.assertContains(r, "Talleres sin profesor")
        self.assertNotContains(r, "public-header")
        self.assertIn("Inicio", r.content.decode().split("</header>", 1)[0])
        self.assertContains(r, 'class="cc-sidebar-brand"')
        self.assertContains(r, 'src="/static/core/img/logo-nueva-generacion.png"')
        self.assertContains(r, 'id="temaBtn"')
        self.assertNotContains(r, "temaMenu")
        self.assertContains(r, 'id="userMenuButton"')
        self.assertContains(r, "Mi cuenta")
        self.assertContains(r, "Cerrar sesión")

        self.client.force_login(self.profesor)
        r = self.client.get(reverse("inicio"))
        self.assertIn(("talleres", "Mis talleres"), r.context["menu"])
        self.assertIn(("inscripciones", "Padrón de mis talleres"), r.context["menu"])
        self.assertNotContains(r, "Solicitudes pendientes")

        self.client.force_login(self.recepcion)
        r = self.client.get(reverse("inicio"))
        self.assertEqual([etiqueta for _, etiqueta in r.context["menu"]],
                         ["Inicio", "Talleres", "Participantes", "Inscripciones"])

        self.client.force_login(self.admin)
        r = self.client.get(reverse("inicio"))
        self.assertEqual([etiqueta for _, etiqueta in r.context["menu"]], ["Inicio", "Reportes"])
        r = self.client.get(reverse("reportes"))
        self.assertIn("Reportes", r.content.decode().split("</header>", 1)[0])

    def test_recepcion_no_edita_talleres(self):
        self.client.force_login(self.recepcion)
        self.assertRedirects(self.client.get(reverse("taller_nuevo")), reverse("talleres"))

    def test_profesor_solo_ve_sus_talleres(self):
        self.client.force_login(self.profesor)
        r = self.client.get(reverse("talleres"))
        self.assertEqual(list(r.context["talleres"]), [self.taller])

    def test_profesor_consulta_solo_su_padron_sin_datos_de_contacto(self):
        Inscripcion.objects.create(participante=self.p[0], taller=self.taller, fecha=timezone.localdate())
        Inscripcion.objects.create(participante=self.p[1], taller=self.otro, fecha=timezone.localdate())
        self.client.force_login(self.profesor)
        r = self.client.get(reverse("inscripciones"), {"t": self.otro.pk})
        self.assertEqual(r.context["talleres"], [self.taller])
        self.assertContains(r, self.p[0].nombres)
        self.assertNotContains(r, self.p[1].nombres)
        self.assertNotContains(r, self.p[0].telefono)
        self.assertNotContains(r, "Cancelar inscripción")
        csv = self.client.get(reverse("inscripciones"), {"t": self.taller.pk, "exportar": "csv"})
        self.assertNotIn(self.p[0].telefono, csv.content.decode("utf-8-sig"))

    def test_profesor_no_puede_inscribir_ni_cancelar(self):
        ins = Inscripcion.objects.create(participante=self.p[0], taller=self.taller, fecha=timezone.localdate())
        self.client.force_login(self.profesor)
        r = self.client.post(reverse("inscribir"), {"participante": self.p[1].pk, "taller": self.taller.pk})
        self.assertEqual(r.status_code, 403)
        r = self.client.post(reverse("retirar_inscripcion", args=[ins.pk]))
        self.assertEqual(r.status_code, 403)
        ins.refresh_from_db()
        self.assertEqual(ins.estado, Inscripcion.ACTIVA)


class InscripcionTests(Base):
    def test_respeta_capacidad(self):
        for p in self.p[:2]:
            srv_ins.inscribir(participante_id=p.pk, taller_id=self.taller.pk, usuario=self.recepcion)
        with self.assertRaisesMessage(ReglaNegocio, "vacantes"):
            srv_ins.inscribir(participante_id=self.p[2].pk, taller_id=self.taller.pk, usuario=self.recepcion)
        self.assertEqual(self.taller.inscripciones.count(), 2)

    def test_no_duplica(self):
        srv_ins.inscribir(participante_id=self.p[0].pk, taller_id=self.otro.pk, usuario=self.recepcion)
        with self.assertRaisesMessage(ReglaNegocio, "ya está inscrito"):
            srv_ins.inscribir(participante_id=self.p[0].pk, taller_id=self.otro.pk, usuario=self.recepcion)

    def test_taller_cancelado_o_participante_de_baja(self):
        Taller.objects.filter(pk=self.otro.pk).update(estado=Taller.CANCELADO)
        with self.assertRaises(ReglaNegocio):
            srv_ins.inscribir(participante_id=self.p[0].pk, taller_id=self.otro.pk, usuario=self.recepcion)
        Participante.objects.filter(pk=self.p[1].pk).update(activo=False)
        with self.assertRaisesMessage(ReglaNegocio, "baja"):
            srv_ins.inscribir(participante_id=self.p[1].pk, taller_id=self.taller.pk, usuario=self.recepcion)

    def test_limite_de_talleres_por_participante(self):
        cfg = Configuracion.actual()
        cfg.max_talleres_por_participante = 1
        cfg.save()
        srv_ins.inscribir(participante_id=self.p[0].pk, taller_id=self.taller.pk, usuario=self.recepcion)
        with self.assertRaisesMessage(ReglaNegocio, "máximo"):
            srv_ins.inscribir(participante_id=self.p[0].pk, taller_id=self.otro.pk, usuario=self.recepcion)

    def test_datos_invalidos(self):
        with self.assertRaises(ReglaNegocio):
            srv_ins.inscribir(participante_id="abc", taller_id=self.taller.pk, usuario=self.recepcion)

    def test_vista_inscribir_y_retirar(self):
        self.client.force_login(self.recepcion)
        self.client.post(reverse("inscribir"), {"participante": self.p[0].pk, "taller": self.taller.pk})
        ins = Inscripcion.objects.get()
        self.assertEqual(ins.registrada_por, self.recepcion)
        self.client.post(reverse("retirar_inscripcion", args=[ins.pk]))
        ins.refresh_from_db()
        self.assertEqual(ins.estado, Inscripcion.CANCELADA)
        self.assertEqual(ins.cancelada_por, self.recepcion)
        self.assertIsNotNone(ins.cancelada_en)
        self.assertEqual(self.taller.inscritos, 0)
        nueva = srv_ins.inscribir(participante_id=self.p[0].pk, taller_id=self.taller.pk, usuario=self.recepcion)
        self.assertNotEqual(nueva.pk, ins.pk)
        self.assertEqual(Inscripcion.objects.count(), 2)

    def test_exportar_padron_csv(self):
        srv_ins.inscribir(participante_id=self.p[0].pk, taller_id=self.taller.pk, usuario=self.recepcion)
        self.client.force_login(self.recepcion)
        r = self.client.get(reverse("inscripciones"), {"t": self.taller.pk, "exportar": "csv"})
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("Alumno 0", r.content.decode("utf-8-sig"))


class CsvSeguroTests(TestCase):
    def test_neutraliza_formulas(self):
        for peligroso in ("=SUMA(A1)", "+51 999", "-2+3", "@cmd", "\tx"):
            self.assertTrue(celda_segura(peligroso).startswith("'"), peligroso)
        self.assertEqual(celda_segura("Ana"), "Ana")
        self.assertEqual(celda_segura(-5), -5)

    def test_participante_malicioso_en_export(self):
        Participante.objects.create(nombres="=HYPERLINK(\"x\")", edad=20, telefono="987654321",
                                    correo="m@correo.com", emergencia="x")
        recepcion = crear_usuario("recepcion_csv", RECEPCION)
        self.client.force_login(recepcion)
        texto = self.client.get(reverse("participantes"), {"exportar": "csv"}).content.decode("utf-8-sig")
        self.assertIn("'=HYPERLINK", texto)


class AsistenciaTests(Base):
    def setUp(self):
        for t in (self.taller, self.otro):
            Inscripcion.objects.create(participante=self.p[0], taller=t, fecha=timezone.localdate())

    def test_profesor_no_accede_a_taller_ajeno(self):
        self.client.force_login(self.profesor)
        r = self.client.get(reverse("asistencia"), {"t": self.otro.pk})
        self.assertEqual(r.context["taller"], self.taller)
        self.assertEqual(r.context["ts"], [self.taller])

    def test_guardar_asistencia(self):
        self.client.force_login(self.profesor)
        self.client.post(reverse("asistencia"), {"t": self.taller.pk, "f": timezone.localdate().isoformat(),
                                                 "presente": [self.p[0].pk]})
        a = Asistencia.objects.get(taller=self.taller, participante=self.p[0])
        self.assertTrue(a.presente)
        self.assertEqual(a.registrada_por, self.profesor)

    def test_fecha_futura_no_se_guarda(self):
        self.client.force_login(self.profesor)
        manana = (timezone.localdate() + timedelta(days=1)).isoformat()
        self.client.post(reverse("asistencia"), {"t": self.taller.pk, "f": manana, "presente": [self.p[0].pk]})
        self.assertFalse(Asistencia.objects.exists())

    def test_fecha_invalida_muestra_hoy(self):
        self.client.force_login(self.profesor)
        r = self.client.get(reverse("asistencia"), {"t": self.taller.pk, "f": "2026-99-99"})
        self.assertEqual(r.context["fecha"], timezone.localdate())

    def test_guardar_tardanza_tema_e_historial_cinco_sesiones(self):
        hoy = timezone.localdate()
        for d in range(1, 7):
            Asistencia.objects.create(
                taller=self.taller, participante=self.p[0], fecha=hoy - timedelta(days=d),
                presente=(d != 2), estado=Asistencia.FALTA if d == 2 else Asistencia.PRESENTE)
        self.client.force_login(self.profesor)
        self.client.post(reverse("asistencia"), {
            "t": self.taller.pk, "f": hoy.isoformat(),
            f"estado_{self.p[0].pk}": Asistencia.TARDANZA,
            "tema": "Acordes mayores y ritmo",
        })
        a = Asistencia.objects.get(taller=self.taller, participante=self.p[0], fecha=hoy)
        self.assertEqual(a.estado, Asistencia.TARDANZA)
        self.assertTrue(a.presente)
        sesion = SesionAsistencia.objects.get(taller=self.taller, fecha=hoy)
        self.assertEqual(sesion.tema, "Acordes mayores y ritmo")
        r = self.client.get(reverse("asistencia"), {"t": self.taller.pk, "f": hoy.isoformat()})
        self.assertEqual(len(r.context["ultimas_sesiones"]), 5)
        self.assertContains(r, "Acordes mayores y ritmo")
        self.assertContains(r, "cc-dot--falta")
        self.assertContains(r, "cc-pill--tardanza")


class AtencionTests(Base):
    def test_atencion_no_es_accesible_para_los_roles_del_caso(self):
        for usuario in (self.recepcion, self.profesor, self.coordinacion, self.admin):
            self.client.force_login(usuario)
            self.assertEqual(self.client.get(reverse("atencion")).status_code, 403, usuario.username)


class TalleresTests(Base):
    def test_no_hay_accion_para_borrar_talleres(self):
        Inscripcion.objects.create(participante=self.p[0], taller=self.taller, fecha=timezone.localdate())
        self.client.force_login(self.coordinacion)
        r = self.client.post(f"/talleres/{self.taller.pk}/eliminar/")
        self.assertEqual(r.status_code, 404)
        self.assertTrue(Taller.objects.filter(pk=self.taller.pk).exists())

    def test_capacidad_no_menor_a_inscritos(self):
        for p in self.p[:2]:
            Inscripcion.objects.create(participante=p, taller=self.taller, fecha=timezone.localdate())
        self.client.force_login(self.coordinacion)
        r = self.client.post(reverse("taller_editar", args=[self.taller.pk]), {
            "nombre": "Guitarra", "categoria": self.musica.pk, "profesor": "M. Ríos", "horario": "Lun",
            "capacidad": 1, "estado": "", "docente": ""})
        self.assertContains(r, "la capacidad no puede ser menor")

    def test_reporte_ordena_demanda_por_inscripciones_activas(self):
        Inscripcion.objects.create(participante=self.p[0], taller=self.taller, fecha=date(2026, 1, 1))
        Inscripcion.objects.create(participante=self.p[1], taller=self.otro, fecha=date(2026, 1, 1))
        Inscripcion.objects.create(participante=self.p[2], taller=self.otro, fecha=date(2026, 1, 1))
        datos = selectors.reportes()
        self.assertEqual(datos["top"][0], self.otro)

    def test_administracion_consulta_reportes_filtrados_por_periodo(self):
        Inscripcion.objects.create(participante=self.p[0], taller=self.taller, fecha=date(2026, 1, 10))
        cancelada = Inscripcion.objects.create(participante=self.p[1], taller=self.taller, fecha=date(2026, 1, 20))
        cancelada.estado = Inscripcion.CANCELADA
        cancelada.save(update_fields=["estado"])
        Inscripcion.objects.create(participante=self.p[2], taller=self.otro, fecha=date(2026, 2, 10))
        Asistencia.objects.create(taller=self.taller, participante=self.p[0], fecha=date(2026, 1, 10),
                                  presente=True)
        self.client.force_login(self.admin)
        r = self.client.get(reverse("reportes"), {"desde": "2026-01-01", "hasta": "2026-01-31"})
        self.assertEqual(r.status_code, 200)
        kpis = dict(r.context["kpis"])
        self.assertEqual(kpis["Inscripciones del período"], 2)
        self.assertEqual(kpis["Canceladas del período"], 1)
        self.assertEqual(r.context["asistencia_por_taller"][0]["presentes"], 1)
        r = self.client.get(reverse("reportes"), {"desde": "2026-02-01", "hasta": "2026-01-01"})
        self.assertContains(r, "fecha inicial no puede ser posterior")
        self.assertFalse(r.context["hay_datos"])

    def test_filtro_por_estado(self):
        for p in self.p[:2]:
            Inscripcion.objects.create(participante=p, taller=self.taller, fecha=timezone.localdate())
        self.client.force_login(self.coordinacion)
        r = self.client.get(reverse("talleres"), {"e": "lleno"})
        self.assertEqual(list(r.context["talleres"]), [self.taller])


class ParticipantesTests(Base):
    def test_historial_muestra_inscripciones_canceladas(self):
        ins = Inscripcion.objects.create(participante=self.p[0], taller=self.taller, fecha=timezone.localdate())
        srv_ins.retirar(inscripcion_id=ins.pk, usuario=self.recepcion)
        self.client.force_login(self.recepcion)
        r = self.client.get(reverse("participante_historial", args=[self.p[0].pk]))
        self.assertContains(r, self.taller.nombre)
        self.assertContains(r, "Cancelada")

    def test_baja_de_participante_no_es_funcion_de_estos_roles(self):
        self.client.force_login(self.recepcion)
        self.assertEqual(self.client.post(reverse("participante_estado", args=[self.p[0].pk])).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse("participante_estado", args=[self.p[0].pk])).status_code, 403)

    def test_edad_segun_reglas(self):
        self.client.force_login(self.recepcion)
        self.client.post(reverse("participantes"), {"nombres": "Bebé", "edad": 1, "telefono": "987654321",
                                                    "correo": "b@correo.com", "emergencia": "x"})
        self.assertFalse(Participante.objects.filter(nombres="Bebé").exists())


class AdminDjangoTests(Base):
    def test_changelists_del_admin(self):
        su = User.objects.create_superuser("root", "root@correo.com", CLAVE)
        self.client.force_login(su)
        for modelo in ("taller", "participante", "inscripcion", "asistencia", "solicitud", "categoria", "tiposolicitud"):
            self.assertEqual(self.client.get(reverse(f"admin:core_{modelo}_changelist")).status_code, 200, modelo)
        self.assertEqual(self.client.get(reverse("admin:gestion_configuracion_changelist")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:cuentas_intentoacceso_changelist")).status_code, 200)
        inscripcion = Inscripcion.objects.create(
            participante=self.p[0], taller=self.taller, fecha=timezone.localdate())
        r = self.client.get(reverse("admin:core_inscripcion_delete", args=[inscripcion.pk]))
        self.assertEqual(r.status_code, 403)


class DemoTests(TestCase):
    def test_cargar_demo(self):
        from io import StringIO
        mrios = User.objects.create_user("mrios", password=CLAVE)
        mrios.groups.add(Group.objects.get(name=ADMIN))
        call_command("cargar_demo", stdout=StringIO())
        self.assertEqual(Taller.objects.count(), 5)
        self.assertFalse(Categoria.objects.filter(nombre="Arte").exists())
        self.assertEqual(Taller.objects.get(nombre="Guitarra").docente.username, "mrios")
        self.assertEqual(Taller.objects.get(nombre="Acuarela").docente.username, "lparedes")
        self.assertEqual(Taller.objects.get(nombre="Marinera").docente.username, "cvega")
        self.assertEqual(Taller.objects.get(nombre="Clown").docente.username, "rsoto")
        self.assertEqual(Taller.objects.get(nombre="Comprensión lectora").docente.username, "aluna")
        mrios.refresh_from_db()
        self.assertTrue(mrios.groups.filter(name=PROFESOR).exists())
        self.assertFalse(mrios.groups.filter(name=ADMIN).exists())
        self.assertTrue(mrios.check_password(CLAVE))
        self.assertTrue(User.objects.get(username="pnavarro").check_password("12345678"))
        self.assertTrue(User.objects.get(username="gmorales").check_password("12345678"))
