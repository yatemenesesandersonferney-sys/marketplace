#!/usr/bin/env bash
# Paso de compilación para plataformas como Render o Railway.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
