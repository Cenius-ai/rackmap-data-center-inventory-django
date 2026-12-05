"""Dashboard: totals, per-site summary and the newest devices."""
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render

from ..models import Cable, Device, Prefix, Rack, Site


@login_required
def dashboard(request):
    sites = (
        Site.objects.annotate(
            rack_total=Count("racks", distinct=True),
            device_total=Count("racks__devices", distinct=True),
        )
        .order_by("name")
    )
    totals = {
        "sites": sites.count(),
        "racks": Rack.objects.count(),
        "devices": Device.objects.count(),
        "cables": Cable.objects.count(),
        "prefixes": Prefix.objects.count(),
        "interfaces": Device.objects.aggregate(n=Count("interfaces"))["n"] or 0,
    }
    recent_devices = (
        Device.objects.select_related("rack__site")
        .order_by("-created_at", "-pk")[:8]
    )
    recent_cables = (
        Cable.objects.select_related(
            "a_interface__device", "b_interface__device", "a_interface", "b_interface"
        )
        .order_by("-created_at", "-pk")[:5]
    )
    role_breakdown = (
        Device.objects.values("role").annotate(total=Count("id")).order_by("-total", "role")
    )
    role_labels = dict(Device.ROLE_CHOICES)
    roles = [
        {
            "role": row["role"],
            "label": role_labels.get(row["role"], row["role"]),
            "total": row["total"],
        }
        for row in role_breakdown
    ]
    return render(
        request,
        "dashboard.html",
        {
            "nav": "dashboard",
            "sites": sites,
            "totals": totals,
            "recent_devices": recent_devices,
            "recent_cables": recent_cables,
            "roles": roles,
        },
    )
