#!/bin/sh
set -eu
python manage.py collectstatic --noinput
exec gunicorn CommuteX.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers 2 --timeout 60 --access-logfile - --error-logfile -
