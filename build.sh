#!/usr/bin/env bash
# Paso de compilación para plataformas como Render o Railway.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Carga las tiendas y productos de demostración con sus fotos (sin duplicar).
if [ "${SEMBRAR_CATALOGO:-false}" = "true" ]; then
    python manage.py sembrar_catalogo
fi
