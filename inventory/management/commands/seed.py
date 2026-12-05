"""`manage.py seed` — alias for seed_demo, the command the platform runs."""
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Alias for seed_demo: create the demo user and demo inventory."

    def add_arguments(self, parser):
        parser.add_argument("--flush", action="store_true", help="Clear inventory before seeding.")

    def handle(self, *args, **options):
        call_command("seed_demo", flush=options.get("flush", False))
