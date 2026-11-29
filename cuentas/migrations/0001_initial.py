from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="IntentoAcceso",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("usuario", models.CharField(max_length=150)),
                ("ip", models.GenericIPAddressField(blank=True, null=True)),
                ("exitoso", models.BooleanField(default=False)),
                ("fecha", models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
            options={
                "verbose_name": "intento de acceso",
                "verbose_name_plural": "intentos de acceso",
                "ordering": ["-fecha"],
                "indexes": [models.Index(fields=["usuario", "ip", "fecha"], name="intento_usuario_ip_fecha")],
            },
        ),
    ]
