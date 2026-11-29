#!/usr/bin/env bash
# Script de build para Render (Build Command: ./build.sh)
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py inicializar
