import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import core.validators


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Configuracion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nombre", models.CharField(default="Nueva Generación", max_length=80, verbose_name="nombre del centro")),
                ("subtitulo", models.CharField(default="Centro Cultural", max_length=80, verbose_name="subtítulo")),
                ("eslogan", models.CharField(blank=True, default="Arte, música y cultura para todas las edades", max_length=160)),
                ("logo_claro", models.ImageField(blank=True, upload_to="marca/", verbose_name="logo para fondo claro")),
                ("logo_oscuro", models.ImageField(blank=True, upload_to="marca/", verbose_name="logo para fondo oscuro")),
                ("color_primario", models.CharField(default="#012963", max_length=7, validators=[core.validators.color_hex])),
                ("color_acento", models.CharField(default="#0072D2", max_length=7, validators=[core.validators.color_hex])),
                ("tema_predeterminado", models.CharField(choices=[("auto", "Automático (según el dispositivo)"), ("claro", "Claro"), ("oscuro", "Oscuro")], default="auto", max_length=6)),
                ("umbral_inasistencias", models.PositiveSmallIntegerField(default=3, help_text="Faltas a partir de las cuales se marca una alerta roja.", validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(30)])),
                ("login_intentos_max", models.PositiveSmallIntegerField(default=5, validators=[django.core.validators.MinValueValidator(3), django.core.validators.MaxValueValidator(20)], verbose_name="intentos de login permitidos")),
                ("login_bloqueo_minutos", models.PositiveSmallIntegerField(default=5, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(1440)], verbose_name="minutos de bloqueo")),
                ("edad_minima", models.PositiveSmallIntegerField(default=3, validators=[django.core.validators.MaxValueValidator(120)])),
                ("edad_maxima", models.PositiveSmallIntegerField(default=99, validators=[django.core.validators.MaxValueValidator(120)])),
                ("max_talleres_por_participante", models.PositiveSmallIntegerField(default=0, help_text="0 = sin límite.", verbose_name="máximo de talleres activos por participante")),
                ("permitir_recuperar_clave", models.BooleanField(default=True, verbose_name="permitir recuperar contraseña por correo")),
                ("google_login_activo", models.BooleanField(default=True, verbose_name="permitir iniciar sesión con Google")),
                ("google_dominio", models.CharField(blank=True, help_text="Ej.: micentro.pe. Vacío = cualquier correo que esté registrado en un usuario.", max_length=120, verbose_name="dominio permitido para Google")),
                ("actualizado", models.DateTimeField(auto_now=True)),
                ("actualizado_por", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "configuración",
                "verbose_name_plural": "configuración",
            },
        ),
    ]
