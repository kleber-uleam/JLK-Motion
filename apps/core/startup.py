"""Semilla de la demo al arrancar el servidor.

En el plan free de Render no hay Shell y el build puede no tener la base a
mano, así que el arranque revisa si el catálogo está vacío y lo siembra.
"""

import logging
import os

from django.core.management import call_command

logger = logging.getLogger("apps.core.startup")


def seed_demo() -> None:
    """Siembra la demo si la base está vacía. Nunca impide el arranque."""
    if os.environ.get("SEED_DEMO", "true").strip().lower() == "false":
        logger.info("SEMILLA: desactivada por SEED_DEMO=false.")
        return
    try:
        call_command("seed", "--if-empty")
    except Exception:
        logger.exception(
            "SEMILLA: no se pudo sembrar la demo; el servicio arranca igual."
        )
