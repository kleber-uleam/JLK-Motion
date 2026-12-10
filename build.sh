#!/usr/bin/env bash
# Build de Render: dependencias, estáticos y migraciones.
# Las migraciones van acá porque el plan free no admite preDeployCommand.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Sin Shell en el plan free, la semilla va en el build. --reset vuelve la demo
# a un estado conocido en cada deploy (decisión aceptada para la demo).
if [ "${SEED_DEMO:-false}" = "true" ]; then
  python manage.py seed --reset
fi
