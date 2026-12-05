"""Racks: list, create, edit, guarded delete and the unit-by-unit elevation."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from ..elevation import build_elevation, occupancy_summary
from ..forms import RackForm
from ..models import Rack, Site


def _site_from_reference(reference: str) -> Site | None:
    """Racks can be created from a site page link (`?site=<slug>`)."""
    if not reference:
        return None
    if reference.isdigit():
        return Site.objects.filter(pk=int(reference)).first()
    return Site.objects.filter(slug=reference).first()


@login_required
def rack_list(request):
    racks = (
        Rack.objects.select_related("site")
        .prefetch_related("devices")
        .annotate(device_total=Count("devices", distinct=True))
        .order_by("site__name", "name")
    )
    return render(request, "racks/list.html", {"nav": "racks", "racks": racks})


@login_required
def rack_detail(request, pk):
    rack = get_object_or_404(Rack.objects.select_related("site"), pk=pk)
    devices = list(rack.devices.select_related("rack__site").order_by("-position"))
    return render(
        request,
        "racks/detail.html",
        {
            "nav": "racks",
            "rack": rack,
            "rows": build_elevation(rack, devices),
            "devices": devices,
            "summary": occupancy_summary(rack, devices),
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def rack_create(request):
    site_ref = (request.GET.get("site") or "").strip()
    site = _site_from_reference(site_ref)
    initial = {"site": site.pk} if site else {}
    form = RackForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        rack = form.save()
        messages.success(request, f"Rack “{rack.name}” added to {rack.site.name}.")
        return redirect("rack-detail", pk=rack.pk)
    return render(
        request,
        "racks/form.html",
        {"nav": "racks", "form": form, "mode": "create", "site_ref": site_ref},
    )


@login_required
@require_http_methods(["GET", "POST"])
def rack_edit(request, pk):
    rack = get_object_or_404(Rack.objects.select_related("site"), pk=pk)
    form = RackForm(request.POST or None, instance=rack)
    if request.method == "POST" and form.is_valid():
        rack = form.save()
        messages.success(request, f"Rack “{rack.name}” updated.")
        return redirect("rack-detail", pk=rack.pk)
    return render(
        request,
        "racks/form.html",
        {"nav": "racks", "form": form, "mode": "edit", "rack": rack},
    )


@login_required
@require_http_methods(["GET", "POST"])
def rack_delete(request, pk):
    rack = get_object_or_404(Rack.objects.select_related("site"), pk=pk)
    devices = list(rack.devices.order_by("position"))
    if request.method == "POST":
        if devices:
            names = ", ".join(f"{device.name} ({device.u_range})" for device in devices)
            messages.error(
                request,
                f"“{rack.name}” still has {len(devices)} device(s) mounted: {names}. "
                "Unmount them before deleting the rack.",
            )
            return render(
                request,
                "racks/confirm_delete.html",
                {"nav": "racks", "rack": rack, "devices": devices},
            )
        name, site_slug = rack.name, rack.site.slug
        rack.delete()
        messages.success(request, f"Rack “{name}” deleted.")
        return redirect("site-detail", slug=site_slug)
    return render(
        request,
        "racks/confirm_delete.html",
        {"nav": "racks", "rack": rack, "devices": devices},
    )
