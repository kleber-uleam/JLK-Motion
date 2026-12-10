#!/usr/bin/env bash
# Build de Render: dependencias, estáticos y migraciones.
# Las migraciones van acá porque el plan free no admite preDeployCommand.
set -o errexit

pip install -r requirements.txt
# Falla acá y no como un 500 en la página si una plantilla apunta a un
# estático que no existe.
python manage.py check_static_refs
python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Sin Shell en el plan free, la semilla va en el build. --reset vuelve la demo
# a un estado conocido en cada deploy (decisión aceptada para la demo).
# Se siembra por defecto: si SEED_DEMO no llegó al build, el sitio no queda
# vacío. SEED_DEMO=false la desactiva.
if [ "${SEED_DEMO:-true}" != "false" ]; then
  echo "SEMILLA: sembrando la demo del build"
  python manage.py seed --reset
fi
