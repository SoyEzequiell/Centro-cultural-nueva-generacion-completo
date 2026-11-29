"""Paso 3/3: reemplaza los textos por las claves foráneas y ajusta etiquetas/orden."""
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [("core", "0004_poblar_catalogos")]

    operations = [
        migrations.RemoveField(model_name="taller", name="categoria"),
        migrations.RenameField(model_name="taller", old_name="categoria_fk", new_name="categoria"),
        migrations.AlterField(
            model_name="taller",
            name="categoria",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="talleres", to="core.categoria", verbose_name="categoría"),
        ),
        migrations.RemoveField(model_name="solicitud", name="tipo"),
        migrations.RenameField(model_name="solicitud", old_name="tipo_fk", new_name="tipo"),
        migrations.AlterField(
            model_name="solicitud",
            name="tipo",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="solicitudes", to="core.tiposolicitud"),
        ),
        migrations.AlterField(
            model_name="taller",
            name="profesor",
            field=models.CharField(max_length=120, verbose_name="profesor (nombre visible)"),
        ),
        migrations.AlterField(
            model_name="taller",
            name="estado",
            field=models.CharField(blank=True, choices=[("", "Activo (abierto o lleno según cupos)"), ("finalizado", "Finalizado"), ("cancelado", "Cancelado")], default="", max_length=12),
        ),
        migrations.AlterField(
            model_name="participante",
            name="nombres",
            field=models.CharField(max_length=150, verbose_name="nombres y apellidos"),
        ),
        migrations.AlterField(
            model_name="participante",
            name="telefono",
            field=models.CharField(max_length=20, verbose_name="teléfono"),
        ),
        migrations.AlterModelOptions(
            name="taller",
            options={"ordering": ["nombre"], "verbose_name_plural": "talleres"},
        ),
        migrations.AddIndex(
            model_name="solicitud",
            index=models.Index(fields=["atendida", "fecha"], name="solicitud_estado_fecha"),
        ),
    ]
