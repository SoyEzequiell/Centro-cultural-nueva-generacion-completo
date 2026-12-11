from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0006_remove_inscripcion_inscripcion_unica_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="taller",
            name="imagen",
            field=models.ImageField(blank=True, upload_to="talleres/", verbose_name="imagen"),
        ),
    ]
