from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.db import models
from django.db.models import Count, F, Q
from django.templatetags.static import static

from .validators import color_hex


# ------------------------------------------------------------------ catálogos (editables en /gestion/)
class Categoria(models.Model):
    nombre = models.CharField(max_length=60, unique=True)
    color = models.CharField(max_length=7, default="#012963", validators=[color_hex])
    activa = models.BooleanField(default=True)
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["orden", "nombre"]
        verbose_name = "categoría"
        verbose_name_plural = "categorías"

    def __str__(self):
        return self.nombre

class TipoSolicitud(models.Model):
    nombre = models.CharField(max_length=40, unique=True)
    libera_cupo = models.BooleanField(
        "libera el cupo al atenderse", default=False,
        help_text="Al marcarla como atendida, retira al participante del taller indicado.")
    requiere_taller = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["orden", "nombre"]
        verbose_name = "tipo de solicitud"
        verbose_name_plural = "tipos de solicitud"

    def __str__(self):
        return self.nombre


# ------------------------------------------------------------------ talleres
class TallerQuerySet(models.QuerySet):
    def con_conteo(self):
        """Anota `n_inscritos` en una sola consulta (evita N+1)."""
        return self.annotate(
            n_inscritos=Count("inscripciones", filter=Q(inscripciones__estado=Inscripcion.ACTIVA), distinct=True)
        )

    def por_estado(self, estado: str):
        """Filtra por estado visible: abierto, lleno, cancelado o finalizado. Requiere con_conteo()."""
        if estado == "abierto":
            return self.filter(estado="", n_inscritos__lt=F("capacidad"))
        if estado == "lleno":
            return self.filter(estado="", n_inscritos__gte=F("capacidad"))
        if estado in (Taller.FINALIZADO, Taller.CANCELADO):
            return self.filter(estado=estado)
        return self

    def activos(self):
        return self.filter(estado="")


class Taller(models.Model):
    FINALIZADO, CANCELADO = "finalizado", "cancelado"
    ESTADOS = [("", "Activo (abierto o lleno según cupos)"), (FINALIZADO, "Finalizado"), (CANCELADO, "Cancelado")]
    ESTADOS_FILTRO = [("abierto", "Abierto"), ("lleno", "Lleno"), (FINALIZADO, "Finalizado"), (CANCELADO, "Cancelado")]

    nombre = models.CharField(max_length=120)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="talleres",
                                  verbose_name="categoría")
    profesor = models.CharField("profesor (nombre visible)", max_length=120)
    horario = models.CharField(max_length=60)
    capacidad = models.PositiveIntegerField(default=10)
    estado = models.CharField(max_length=12, choices=ESTADOS, blank=True, default="")
    imagen = models.ImageField(
        "imagen",
        upload_to="talleres/",
        blank=True,
        help_text="Usa una imagen cuadrada, por ejemplo 800 × 800 px.",
    )
    docente = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="talleres_a_cargo", verbose_name="docente (usuario)",
        limit_choices_to={"groups__name": "Profesor", "is_active": True},
        help_text="Usuario con rol Profesor que toma la asistencia de este taller.")

    objects = TallerQuerySet.as_manager()

    class Meta:
        ordering = ["nombre"]
        verbose_name_plural = "talleres"

    def __str__(self):
        return self.nombre

    @property
    def imagen_publica_url(self):
        if not self.imagen:
            return ""
        static_path = f"core/img/talleres/{Path(self.imagen.name).name}"
        if finders.find(static_path):
            return static(static_path)
        return self.imagen.url

    @property
    def inscritos(self) -> int:
        n = getattr(self, "n_inscritos", None)
        return self.inscripciones.filter(estado=Inscripcion.ACTIVA).count() if n is None else n

    @property
    def cupos(self) -> int:
        return max(self.capacidad - self.inscritos, 0)

    @property
    def estado_visible(self) -> str:
        if self.estado:
            return self.estado
        return "lleno" if self.inscritos >= self.capacidad else "abierto"

    @property
    def estado_info(self) -> tuple[str, str]:
        """(etiqueta, color Bootstrap)"""
        return {"abierto": ("Abierto", "success"), "lleno": ("Lleno", "danger"),
                self.FINALIZADO: ("Finalizado", "secondary"),
                self.CANCELADO: ("Cancelado", "dark")}[self.estado_visible]

    @property
    def abierto(self) -> bool:
        return self.estado_visible == "abierto"

    @property
    def porcentaje(self) -> int:
        return min(100, round(self.inscritos / self.capacidad * 100)) if self.capacidad else 0


# ------------------------------------------------------------------ participantes
class Participante(models.Model):
    nombres = models.CharField("nombres y apellidos", max_length=150)
    edad = models.PositiveIntegerField()
    telefono = models.CharField("teléfono", max_length=20)
    correo = models.EmailField()
    emergencia = models.CharField("contacto de emergencia", max_length=200)
    activo = models.BooleanField(default=True, help_text="Los dados de baja no pueden inscribirse.")

    class Meta:
        ordering = ["nombres"]

    def __str__(self):
        return self.nombres


class Inscripcion(models.Model):
    ACTIVA, CANCELADA = "activa", "cancelada"
    ESTADOS = [(ACTIVA, "Activa"), (CANCELADA, "Cancelada")]

    participante = models.ForeignKey(Participante, on_delete=models.PROTECT, related_name="inscripciones")
    taller = models.ForeignKey(Taller, on_delete=models.PROTECT, related_name="inscripciones")
    fecha = models.DateField()
    estado = models.CharField(max_length=10, choices=ESTADOS, default=ACTIVA)
    registrada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                       on_delete=models.SET_NULL, related_name="+")
    cancelada_en = models.DateTimeField(null=True, blank=True)
    cancelada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                      on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["fecha", "id"]
        constraints = [models.UniqueConstraint(
            fields=["participante", "taller"], condition=Q(estado="activa"), name="inscripcion_activa_unica")]
        verbose_name = "inscripción"
        verbose_name_plural = "inscripciones"

    def __str__(self):
        return f"{self.participante} → {self.taller}"


class Asistencia(models.Model):
    PRESENTE, TARDANZA, FALTA = "presente", "tardanza", "falta"
    ESTADOS = [(PRESENTE, "Presente"), (TARDANZA, "Tardanza"), (FALTA, "Falta")]

    taller = models.ForeignKey(Taller, on_delete=models.PROTECT, related_name="asistencias")
    participante = models.ForeignKey(Participante, on_delete=models.PROTECT, related_name="asistencias")
    fecha = models.DateField()
    presente = models.BooleanField(default=True)
    estado = models.CharField(max_length=10, choices=ESTADOS, default=PRESENTE)
    registrada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                       on_delete=models.SET_NULL, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["taller", "participante", "fecha"], name="asistencia_unica")]

    def __str__(self):
        return f"{self.participante} · {self.taller} · {self.fecha}"


class SesionAsistencia(models.Model):
    taller = models.ForeignKey(Taller, on_delete=models.CASCADE, related_name="sesiones_asistencia")
    fecha = models.DateField()
    tema = models.CharField("tema de la clase / observación", max_length=200, blank=True)
    registrada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                       on_delete=models.SET_NULL, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["taller", "fecha"], name="sesion_asistencia_unica")]
        ordering = ["-fecha"]
        verbose_name = "sesión de asistencia"
        verbose_name_plural = "sesiones de asistencia"

    def __str__(self):
        return f"{self.taller} · {self.fecha}"


class SolicitudQuerySet(models.QuerySet):
    def pendientes(self):
        return self.filter(atendida=False)


class Solicitud(models.Model):
    participante = models.ForeignKey(Participante, on_delete=models.PROTECT, related_name="solicitudes")
    tipo = models.ForeignKey(TipoSolicitud, on_delete=models.PROTECT, related_name="solicitudes")
    taller = models.ForeignKey(Taller, null=True, blank=True, on_delete=models.PROTECT)
    detalle = models.CharField(max_length=300)
    atendida = models.BooleanField(default=False)
    fecha = models.DateField()
    atendida_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="+")
    fecha_atencion = models.DateTimeField(null=True, blank=True)

    objects = SolicitudQuerySet.as_manager()

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name_plural = "solicitudes"
        indexes = [models.Index(fields=["atendida", "fecha"], name="solicitud_estado_fecha")]

    def __str__(self):
        return f"{self.tipo} · {self.participante}"
