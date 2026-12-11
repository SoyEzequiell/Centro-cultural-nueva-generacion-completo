from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [("core", "0007_categoria_lectura_verde")]

    operations = [
        migrations.AlterField(
            model_name="taller",
            name="imagen",
            field=models.ImageField(
                blank=True,
                help_text="Usa una imagen cuadrada, por ejemplo 800 × 800 px.",
                upload_to="talleres/",
                verbose_name="imagen",
            ),
        ),
    ]
