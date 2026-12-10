"""
WSGI config for config project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()

# Sin Shell en el plan free: si el build no alcanzó a sembrar, el arranque
# siembra la demo cuando el catálogo está vacío. Deja el resultado en el log.
from apps.core.startup import seed_demo  # noqa: E402

seed_demo()
