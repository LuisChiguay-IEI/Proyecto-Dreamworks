#!/usr/bin/env bash
# Script de build para Render (PPT 4). Se ejecuta en cada deploy.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate

# Solo la primera vez: copia cuentas, películas y consultas de db.sqlite3 a PostgreSQL.
python manage.py importar_sqlite || echo "AVISO: no se pudieron importar los datos de db.sqlite3."

python manage.py asignar_permisos

# Crea el administrador si se definieron estas variables en Render:
# DJANGO_SUPERUSER_USUARIO, DJANGO_SUPERUSER_CORREO, DJANGO_SUPERUSER_PASSWORD
if [ -n "$DJANGO_SUPERUSER_USUARIO" ]; then
  python manage.py createsuperuser --noinput || echo "El administrador ya existe."
fi
