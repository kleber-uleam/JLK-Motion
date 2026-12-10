"""Comprobación de los estáticos que referencian las plantillas."""

import re
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.template.loaders.app_directories import get_app_template_dirs

# Sólo se revisan los argumentos literales: {% static 'css/jlk.css' %}.
# Los dinámicos ({% static product.fallback_image %}) se resuelven al renderizar
# y no se pueden comprobar sin datos.
STATIC_TAG = re.compile(
    r"""\{%\s*static\s+(?P<argumento>'[^']*'|"[^"]*")"""
    r"""(?:\s+as\s+\w+)?\s*%\}"""
)


def template_dirs() -> list[Path]:
    """Directorios de plantillas del proyecto y de las apps instaladas."""
    dirs: list[Path] = []
    for backend in settings.TEMPLATES:
        dirs.extend(Path(directory) for directory in backend.get("DIRS", []))
    dirs.extend(Path(directory) for directory in get_app_template_dirs("templates"))
    return [directory for directory in dirs if directory.is_dir()]


def static_refs(source: str) -> list[str]:
    """Nombres de estáticos literales que aparecen en una plantilla."""
    return [
        match.group("argumento")[1:-1]
        for match in STATIC_TAG.finditer(source)
    ]


def missing_static_refs(directories, find=None):
    """Lista (plantilla, estático) de las referencias que no existen."""
    find = find or finders.find
    missing = []
    for directory in directories:
        for template in sorted(Path(directory).rglob("*.html")):
            for name in static_refs(template.read_text(encoding="utf-8")):
                if not find(name):
                    missing.append((template, name))
    return missing
