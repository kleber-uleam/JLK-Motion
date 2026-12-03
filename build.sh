#!/usr/bin/env bash
# Build de Render: dependencias, estáticos y migraciones.
# Las migraciones van acá porque el plan free no admite preDeployCommand.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
