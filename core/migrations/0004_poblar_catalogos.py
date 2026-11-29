"""Paso 2/3: crea categorías y tipos a partir de los textos existentes y enlaza cada registro."""
from django.db import migrations

CATEGORIAS = [("Música", "#0072D2"), ("Danza", "#8E33A4"), ("Teatro", "#FC8B00"), ("Arte", "#178736")]
TIPOS = [  # nombre, libera_cupo, requiere_taller
    ("Petición", False, False), ("Cambio de horario", False, True), ("Cancelación", True, True)]


def poblar(apps, schema_editor):
    Categoria = apps.get_model("core", "Categoria")
    TipoSolicitud = apps.get_model("core", "TipoSolicitud")
    Taller = apps.get_model("core", "Taller")
    Solicitud = apps.get_model("core", "Solicitud")

    for i, (nombre, color) in enumerate(CATEGORIAS):
        Categoria.objects.get_or_create(nombre=nombre, defaults={"color": color, "orden": i})
    for t in Taller.objects.all():
        nombre = (t.categoria or "").strip()[:60] or "General"
        cat, _ = Categoria.objects.get_or_create(nombre=nombre, defaults={"orden": 50})
        t.categoria_fk = cat
        t.save(update_fields=["categoria_fk"])

    for i, (nombre, libera, requiere) in enumerate(TIPOS):
        TipoSolicitud.objects.get_or_create(
            nombre=nombre, defaults={"libera_cupo": libera, "requiere_taller": requiere, "orden": i})
    for s in Solicitud.objects.all():
        nombre = (s.tipo or "").strip()[:40] or "Petición"
        tipo, _ = TipoSolicitud.objects.get_or_create(nombre=nombre, defaults={"orden": 50})
        s.tipo_fk = tipo
        s.save(update_fields=["tipo_fk"])


def revertir(apps, schema_editor):
    Taller = apps.get_model("core", "Taller")
    Solicitud = apps.get_model("core", "Solicitud")
    for t in Taller.objects.select_related("categoria_fk"):
        t.categoria = t.categoria_fk.nombre if t.categoria_fk_id else ""
        t.save(update_fields=["categoria"])
    for s in Solicitud.objects.select_related("tipo_fk"):
        s.tipo = s.tipo_fk.nombre if s.tipo_fk_id else "Petición"
        s.save(update_fields=["tipo"])


class Migration(migrations.Migration):

    dependencies = [("core", "0003_catalogos")]

    operations = [migrations.RunPython(poblar, revertir)]
