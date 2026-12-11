from django.db import migrations


def establecer_color_lectura(apps, schema_editor):
    Categoria = apps.get_model("core", "Categoria")
    Categoria.objects.update_or_create(
        nombre="Lectura",
        defaults={"color": "#178736", "orden": 4},
    )


def revertir_color_lectura(apps, schema_editor):
    Categoria = apps.get_model("core", "Categoria")
    Categoria.objects.filter(nombre="Lectura").update(color="#F2C94C")


class Migration(migrations.Migration):

    dependencies = [("core", "0004_taller_imagen")]

    operations = [
        migrations.RunPython(establecer_color_lectura, revertir_color_lectura),
    ]
