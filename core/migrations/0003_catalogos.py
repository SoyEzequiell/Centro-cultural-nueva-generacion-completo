"""Paso 1/3: crea los catálogos y columnas temporales para migrar categoría y tipo a claves foráneas."""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import core.validators


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0002_mejoras"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Categoria",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nombre", models.CharField(max_length=60, unique=True)),
                ("color", models.CharField(default="#012963", max_length=7, validators=[core.validators.color_hex])),
                ("activa", models.BooleanField(default=True)),
                ("orden", models.PositiveSmallIntegerField(default=0)),
            ],
            options={"verbose_name": "categoría", "verbose_name_plural": "categorías", "ordering": ["orden", "nombre"]},
        ),
        migrations.CreateModel(
            name="TipoSolicitud",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nombre", models.CharField(max_length=40, unique=True)),
                ("libera_cupo", models.BooleanField(default=False, help_text="Al marcarla como atendida, retira al participante del taller indicado.", verbose_name="libera el cupo al atenderse")),
                ("requiere_taller", models.BooleanField(default=False)),
                ("activo", models.BooleanField(default=True)),
                ("orden", models.PositiveSmallIntegerField(default=0)),
            ],
            options={"verbose_name": "tipo de solicitud", "verbose_name_plural": "tipos de solicitud", "ordering": ["orden", "nombre"]},
        ),
        migrations.AddField(
            model_name="taller",
            name="categoria_fk",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="core.categoria"),
        ),
        migrations.AddField(
            model_name="solicitud",
            name="tipo_fk",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="core.tiposolicitud"),
        ),
        migrations.AddField(
            model_name="participante",
            name="activo",
            field=models.BooleanField(default=True, help_text="Los dados de baja no pueden inscribirse."),
        ),
        migrations.AddField(
            model_name="asistencia",
            name="registrada_por",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to=settings.AUTH_USER_MODEL),
        ),
    ]
