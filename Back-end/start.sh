#!/usr/bin/env bash
set -euo pipefail

python manage.py prepare_database
python manage.py migrate --noinput
python manage.py seed_catalog
exec gunicorn space_games.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers 1 --threads 4 --timeout 120 --access-logfile -
