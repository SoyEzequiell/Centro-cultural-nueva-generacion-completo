#!/usr/bin/env bash
# Build para Render. Build Command recomendado:  bash build.sh
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py inicializar
