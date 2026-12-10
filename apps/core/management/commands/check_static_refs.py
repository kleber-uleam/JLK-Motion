from django.core.management.base import BaseCommand, CommandError

from apps.core.static_checks import missing_static_refs, template_dirs


class Command(BaseCommand):
    help = "Falla el build si una plantilla referencia un estático que no existe."

    def handle(self, *args, **options):
        missing = missing_static_refs(template_dirs())
        if missing:
            detalle = "\n".join(f"  - {path}: {name}" for path, name in missing)
            raise CommandError(
                "Plantillas con estáticos inexistentes:\n"
                f"{detalle}\n"
                "Corregí la ruta o agregá el archivo a static/."
            )
        self.stdout.write(
            self.style.SUCCESS("Todas las plantillas referencian estáticos existentes.")
        )
