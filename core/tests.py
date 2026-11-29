from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from cuentas.roles import ADMIN, COORDINACION, PROFESOR, RECEPCION
from gestion.models import Configuracion

from .exports import celda_segura
from .models import Asistencia, Categoria, Inscripcion, Participante, Solicitud, Taller, TipoSolicitud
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
        cls.taller = Taller.objects.create(nombre="Guitarra", categoria=cls.musica, profesor="M. Ríos",
                                           horario="Lun 5 pm", capacidad=2, docente=cls.profesor)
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


class PermisosTests(Base):
    def test_requiere_login(self):
        r = self.client.get(reverse("talleres"))
        self.assertRedirects(r, reverse("login") + "?next=" + reverse("talleres"))

    def test_matriz_de_acceso(self):
        casos = {
            self.recepcion: {"participantes": 200, "inscripciones": 200, "atencion": 200, "reportes": 403, "asistencia": 403, "gestion_marca": 403},
            self.profesor: {"talleres": 200, "asistencia": 200, "participantes": 403, "inscripciones": 403, "atencion": 403},
            self.coordinacion: {"talleres": 200, "asistencia": 200, "atencion": 200, "reportes": 200, "participantes": 403, "gestion_marca": 403},
        }
        for usuario, vistas in casos.items():
            self.client.force_login(usuario)
            for nombre, esperado in vistas.items():
                self.assertEqual(self.client.get(reverse(nombre)).status_code, esperado, f"{usuario} → {nombre}")

    def test_admin_ve_todo(self):
        self.client.force_login(self.admin)
        for nombre in ("inicio", "talleres", "participantes", "inscripciones", "asistencia", "atencion", "reportes",
                       "taller_nuevo", "mi_cuenta"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)

    def test_recepcion_no_edita_talleres(self):
        self.client.force_login(self.recepcion)
        self.assertRedirects(self.client.get(reverse("taller_nuevo")), reverse("talleres"))

    def test_profesor_solo_ve_sus_talleres(self):
        self.client.force_login(self.profesor)
        r = self.client.get(reverse("talleres"))
        self.assertEqual(list(r.context["talleres"]), [self.taller])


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
        self.assertFalse(Inscripcion.objects.exists())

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
        admin = crear_usuario("admin2", ADMIN)
        self.client.force_login(admin)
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
        self.client.force_login(self.coordinacion)
        r = self.client.get(reverse("asistencia"), {"t": self.taller.pk, "f": "2026-99-99"})
        self.assertEqual(r.context["fecha"], timezone.localdate())


class AtencionTests(Base):
    def test_cancelacion_libera_cupo_y_registra_quien(self):
        Inscripcion.objects.create(participante=self.p[0], taller=self.taller, fecha=timezone.localdate())
        s = Solicitud.objects.create(participante=self.p[0], tipo=self.cancelacion, taller=self.taller,
                                     detalle="Se muda", fecha=timezone.localdate())
        self.client.force_login(self.recepcion)
        self.client.post(reverse("atender", args=[s.pk]))
        s.refresh_from_db()
        self.assertTrue(s.atendida)
        self.assertEqual(s.atendida_por, self.recepcion)
        self.assertIsNotNone(s.fecha_atencion)
        self.assertFalse(Inscripcion.objects.exists())

    def test_cancelacion_exige_inscripcion(self):
        self.client.force_login(self.recepcion)
        self.client.post(reverse("atencion"), {"participante": self.p[0].pk, "tipo": self.cancelacion.pk,
                                               "taller": self.taller.pk, "detalle": "x"})
        self.assertFalse(Solicitud.objects.exists())


class TalleresTests(Base):
    def test_no_elimina_con_inscritos(self):
        Inscripcion.objects.create(participante=self.p[0], taller=self.taller, fecha=timezone.localdate())
        self.client.force_login(self.coordinacion)
        self.client.post(reverse("taller_eliminar", args=[self.taller.pk]))
        self.assertTrue(Taller.objects.filter(pk=self.taller.pk).exists())

    def test_capacidad_no_menor_a_inscritos(self):
        for p in self.p[:2]:
            Inscripcion.objects.create(participante=p, taller=self.taller, fecha=timezone.localdate())
        self.client.force_login(self.coordinacion)
        r = self.client.post(reverse("taller_editar", args=[self.taller.pk]), {
            "nombre": "Guitarra", "categoria": self.musica.pk, "profesor": "M. Ríos", "horario": "Lun",
            "capacidad": 1, "estado": "", "docente": ""})
        self.assertContains(r, "la capacidad no puede ser menor")

    def test_filtro_por_estado(self):
        for p in self.p[:2]:
            Inscripcion.objects.create(participante=p, taller=self.taller, fecha=timezone.localdate())
        self.client.force_login(self.coordinacion)
        r = self.client.get(reverse("talleres"), {"e": "lleno"})
        self.assertEqual(list(r.context["talleres"]), [self.taller])


class ParticipantesTests(Base):
    def test_baja_controlada_libera_cupos_y_conserva_historial(self):
        Inscripcion.objects.create(participante=self.p[0], taller=self.taller, fecha=timezone.localdate())
        self.client.force_login(self.recepcion)
        self.client.post(reverse("participante_estado", args=[self.p[0].pk]))
        self.p[0].refresh_from_db()
        self.assertFalse(self.p[0].activo)
        self.assertFalse(Inscripcion.objects.exists())
        self.assertTrue(Participante.objects.filter(pk=self.p[0].pk).exists())

    def test_solo_admin_elimina_definitivo(self):
        self.client.force_login(self.recepcion)
        self.assertEqual(self.client.post(reverse("participante_eliminar", args=[self.p[0].pk])).status_code, 403)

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


class DemoTests(TestCase):
    def test_cargar_demo(self):
        from io import StringIO
        call_command("cargar_demo", stdout=StringIO())
        self.assertEqual(Taller.objects.count(), 6)
        self.assertTrue(Taller.objects.filter(docente__username="profesor").exists())
