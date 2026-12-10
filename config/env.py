"""Lectura de configuración desde el entorno, sin dependencias externas."""

import os

from django.core.exceptions import ImproperlyConfigured

VERDADEROS = {"1", "true", "yes", "on"}


def env_bool(name: str, default: bool) -> bool:
    """Booleano desde el entorno; vacío o ausente usa `default`."""
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    return raw.lower() in VERDADEROS


def env_list(name: str, default: list[str] | None = None) -> list[str]:
    """Lista separada por comas; vacía o ausente usa `default`."""
    items = [item.strip() for item in os.environ.get(name, "").split(",") if item.strip()]
    return items or list(default or [])


def required_env(name: str) -> str:
    """Valor obligatorio; falla al arrancar si falta, en vez de usar un default."""
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(
            f"Falta la variable de entorno {name}. Definila en Render → Environment."
        )
    return value


def require_database(database_url: str, *, debug: bool) -> str:
    """Cadena de base obligatoria en producción: SQLite efímero pierde los datos."""
    limpia = (database_url or "").strip()
    if limpia:
        return limpia
    if debug:
        return ""
    raise ImproperlyConfigured(
        "Falta DATABASE_URL. En producción la base no puede ser el SQLite "
        "efímero: definí la cadena de Supabase en Render → Environment."
    )
