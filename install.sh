#!/usr/bin/env bash
# Rackmap install: Python dependencies, schema and demo data.
# Installs nothing system-wide, needs no privilege escalation, and never starts
# the server — run `python3 manage.py runserver 0.0.0.0:8000` yourself afterwards.
# Safe to re-run. Works under `sh install.sh` and `bash install.sh`.
set -eu
cd "$(dirname "$0")"

echo "==> Rackmap install"

if ! python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"; then
  echo "Python 3.11 or newer is required. See INSTALL.md." >&2
  exit 1
fi

echo "--> Upgrading pip tooling (skipped quietly when offline)"
python3 -m pip install --upgrade pip setuptools wheel >/dev/null 2>&1 || \
  echo "    (tooling upgrade skipped; continuing with the installed pip)"

echo "--> Installing Python dependencies from requirements.txt"
python3 -m pip install -r requirements.txt

echo "--> Applying database migrations"
python3 manage.py migrate --noinput

echo "--> Loading the demo inventory (idempotent)"
python3 manage.py seed_demo

echo "--> Import self-check"
DJANGO_SETTINGS_MODULE=rackmap.settings python3 -c \
  "import django; django.setup(); import inventory.models; print('    Django', django.get_version(), 'ready')"

echo
echo "==> Install complete."
echo "    Start Rackmap:  python3 manage.py runserver 0.0.0.0:8000"
echo "    Sign in with:   cenius@cenius.ai / cenius"
