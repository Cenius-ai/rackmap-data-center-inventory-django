"""Counts for the persistent rail; skipped entirely for anonymous visitors."""
from __future__ import annotations


def nav_counts(request) -> dict:
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {"nav_counts": {}}

    from .models import Cable, Device, Interface, Prefix, Rack, Site

    return {
        "nav_counts": {
            "sites": Site.objects.count(),
            "racks": Rack.objects.count(),
            "devices": Device.objects.count(),
            "interfaces": Interface.objects.count(),
            "cables": Cable.objects.count(),
            "prefixes": Prefix.objects.count(),
        }
    }
