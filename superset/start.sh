#!/bin/sh
set -eu
# Single replica only. Run migrations separately before scaling out.
superset db upgrade
superset init
exec gunicorn --bind 0.0.0.0:8088 --workers 1 --threads 4 --timeout 120 'superset.app:create_app()'
