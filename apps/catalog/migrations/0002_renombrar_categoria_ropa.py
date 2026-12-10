from django.db import migrations


def renombrar(apps, schema_editor):
    Category = apps.get_model("catalog", "Category")
    Product = apps.get_model("catalog", "Product")
    vieja = Category.objects.filter(slug="indumentaria").first()
    if vieja is None:
        return
    nueva = Category.objects.filter(slug="ropa").first()
    if nueva is not None and nueva.pk != vieja.pk:
        Product.objects.filter(category=vieja).update(category=nueva)
        vieja.delete()
        return
    vieja.name = "Ropa"
    vieja.slug = "ropa"
    vieja.save(update_fields=["name", "slug"])


def revertir(apps, schema_editor):
    Category = apps.get_model("catalog", "Category")
    Category.objects.filter(slug="ropa").update(name="Indumentaria", slug="indumentaria")


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]
    operations = [migrations.RunPython(renombrar, revertir)]
