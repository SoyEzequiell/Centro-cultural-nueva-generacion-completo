import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="inscripcion",
            options={"ordering": ["fecha", "id"], "verbose_name": "inscripción", "verbose_name_plural": "inscripciones"},
        ),
        migrations.AddField(
            model_name="taller",
            name="docente",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name="talleres_a_cargo", to=settings.AUTH_USER_MODEL,
                verbose_name="docente (usuario)",
                limit_choices_to={"groups__name": "Profesor", "is_active": True},
                help_text="Usuario con rol Profesor que toma la asistencia de este taller."),
        ),
        migrations.AddField(
            model_name="inscripcion",
            name="registrada_por",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name="+", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="solicitud",
            name="atendida_por",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name="+", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="solicitud",
            name="fecha_atencion",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
