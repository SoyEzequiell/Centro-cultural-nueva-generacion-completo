from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from core.validators import color_hex


class Configuracion(models.Model):
    """Configuración única de la aplicación, editable desde /gestion/ (siempre pk=1)."""
    TEMAS = [("auto", "Automático (según el dispositivo)"), ("claro", "Claro"), ("oscuro", "Oscuro")]

    # Marca
    nombre = models.CharField("nombre del centro", max_length=80, default="Nueva Generación")
    subtitulo = models.CharField("subtítulo", max_length=80, default="Centro Cultural")
    eslogan = models.CharField(max_length=160, blank=True, default="Arte, música y cultura para todas las edades")
    logo_claro = models.ImageField("logo para fondo claro", upload_to="marca/", blank=True)
    logo_oscuro = models.ImageField("logo para fondo oscuro", upload_to="marca/", blank=True)
    color_primario = models.CharField(max_length=7, default="#012963", validators=[color_hex])
    color_acento = models.CharField(max_length=7, default="#0072D2", validators=[color_hex])
    tema_predeterminado = models.CharField(max_length=6, choices=TEMAS, default="auto")

    # Reglas
    umbral_inasistencias = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(30)],
        help_text="Faltas a partir de las cuales se marca una alerta roja.")
    login_intentos_max = models.PositiveSmallIntegerField(
        "intentos de login permitidos", default=5, validators=[MinValueValidator(3), MaxValueValidator(20)])
    login_bloqueo_minutos = models.PositiveSmallIntegerField(
        "minutos de bloqueo", default=5, validators=[MinValueValidator(1), MaxValueValidator(1440)])
    edad_minima = models.PositiveSmallIntegerField(default=3, validators=[MaxValueValidator(120)])
    edad_maxima = models.PositiveSmallIntegerField(default=99, validators=[MaxValueValidator(120)])
    max_talleres_por_participante = models.PositiveSmallIntegerField(
        "máximo de talleres activos por participante", default=0, help_text="0 = sin límite.")
    permitir_recuperar_clave = models.BooleanField(
        "permitir recuperar contraseña por correo", default=True)

    # Accesos
    google_login_activo = models.BooleanField("permitir iniciar sesión con Google", default=True)
    google_dominio = models.CharField(
        "dominio permitido para Google", max_length=120, blank=True,
        help_text="Ej.: micentro.pe. Vacío = cualquier correo que esté registrado en un usuario.")

    actualizado = models.DateTimeField(auto_now=True)
    actualizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                        on_delete=models.SET_NULL, related_name="+")

    class Meta:
        verbose_name = "configuración"
        verbose_name_plural = "configuración"

    def __str__(self):
        return "Configuración del centro"

    def save(self, *a, **kw):
        self.pk = 1
        super().save(*a, **kw)

    def delete(self, *a, **kw):
        return (0, {})  # la configuración no se borra

    @classmethod
    def actual(cls) -> "Configuracion":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
