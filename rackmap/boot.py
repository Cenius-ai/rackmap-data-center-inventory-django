"""Self-healing boot path.

`python3 manage.py runserver` must reach a working, populated app even when the
clone was never installed: create the schema if it is missing and seed the demo
inventory when it is empty. It runs from the first request (never during app
initialisation), never starts a server, and never runs under management commands
that manage the database themselves.
"""
from __future__ import annotations

import logging
import os
import sys

logger = logging.getLogger("rackmap.boot")

_SKIP_COMMANDS = {
    "migrate",
    "makemigrations",
    "showmigrations",
    "seed",
    "seed_demo",
    "test",
    "collectstatic",
    "flush",
    "check",
    "shell",
    "createsuperuser",
    "dumpdata",
    "loaddata",
}


def _should_run() -> bool:
    if os.environ.get("RACKMAP_AUTOSEED", "1") == "0":
        return False
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    return command == "runserver" and command not in _SKIP_COMMANDS


_DONE = False


def ensure_ready_once() -> None:
    """Run the self-heal at most once per server process, on the first request."""
    global _DONE
    if _DONE:
        return
    _DONE = True
    ensure_ready()


def ensure_ready() -> None:
    if not _should_run():
        return
    try:
        from django.contrib.auth import get_user_model
        from django.core.management import call_command
        from django.db import connection

        tables = set(connection.introspection.table_names())
        if "inventory_site" not in tables or "auth_user" not in tables:
            logger.info("rackmap: schema missing, applying migrations")
            call_command("migrate", interactive=False, verbosity=0)

        from inventory.models import Site

        demo_user = get_user_model().objects.filter(username="cenius").exists()
        if not Site.objects.exists() or not demo_user:
            logger.info("rackmap: empty inventory, loading demo data")
            call_command("seed", verbosity=0)
            logger.info("rackmap: demo data ready")
    except Exception:  # pragma: no cover - boot must not crash the server
        logger.exception("rackmap: boot-time self-heal failed; the app will start anyway")
