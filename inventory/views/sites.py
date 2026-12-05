"""Site list, detail, create, edit and guarded delete."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from ..forms import SiteForm
from ..models import Site


@login_required
def site_list(request):
    sites = (
        Site.objects.annotate(
            rack_total=Count("racks", distinct=True),
            device_total=Count("racks__devices", distinct=True),
            prefix_total=Count("prefixes", distinct=True),
        )
        .order_by("name")
    )
    return render(request, "sites/list.html", {"nav": "sites", "sites": sites})


@login_required
def site_detail(request, slug):
    site = get_object_or_404(Site, slug=slug)
    racks = (
        site.racks.annotate(device_total=Count("devices", distinct=True))
        .prefetch_related("devices")
        .order_by("name")
    )
    prefixes = site.prefixes.order_by("prefix")
    return render(
        request,
        "sites/detail.html",
        {"nav": "sites", "site": site, "racks": racks, "prefixes": prefixes},
    )


@login_required
@require_http_methods(["GET", "POST"])
def site_create(request):
    form = SiteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        site = form.save()
        messages.success(request, f"Site “{site.name}” added.")
        return redirect("site-detail", slug=site.slug)
    return render(
        request, "sites/form.html", {"nav": "sites", "form": form, "mode": "create"}
    )


@login_required
@require_http_methods(["GET", "POST"])
def site_edit(request, slug):
    site = get_object_or_404(Site, slug=slug)
    form = SiteForm(request.POST or None, instance=site)
    if request.method == "POST" and form.is_valid():
        site = form.save()
        messages.success(request, f"Site “{site.name}” updated.")
        return redirect("site-detail", slug=site.slug)
    return render(
        request,
        "sites/form.html",
        {"nav": "sites", "form": form, "mode": "edit", "site": site},
    )


@login_required
@require_http_methods(["GET", "POST"])
def site_delete(request, slug):
    site = get_object_or_404(Site, slug=slug)
    rack_total = site.racks.count()
    if request.method == "POST":
        if rack_total:
            messages.error(
                request,
                f"“{site.name}” still has {rack_total} rack(s). Move or delete those racks first.",
            )
            return render(
                request,
                "sites/confirm_delete.html",
                {"nav": "sites", "site": site, "rack_total": rack_total},
            )
        name = site.name
        site.delete()
        messages.success(request, f"Site “{name}” deleted.")
        return redirect("site-list")
    return render(
        request,
        "sites/confirm_delete.html",
        {"nav": "sites", "site": site, "rack_total": rack_total},
    )
