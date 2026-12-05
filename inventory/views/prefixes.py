"""Per-site IP prefixes: list with site filter, add, delete."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from ..forms import PrefixForm
from ..models import Prefix, Site


@login_required
def prefix_list(request):
    sites = Site.objects.order_by("name")
    site_slug = (request.GET.get("site") or "").strip()
    prefixes = Prefix.objects.select_related("site").order_by("site__name", "prefix")
    selected_site = None
    if site_slug:
        selected_site = sites.filter(slug=site_slug).first()
        prefixes = prefixes.filter(site=selected_site) if selected_site else prefixes.none()
    return render(
        request,
        "prefixes/list.html",
        {
            "nav": "prefixes",
            "prefixes": prefixes,
            "sites": sites,
            "selected_site": selected_site,
            "site_filter": site_slug,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def prefix_create(request):
    initial = {}
    site_slug = (request.GET.get("site") or "").strip()
    if site_slug:
        site = Site.objects.filter(slug=site_slug).first()
        if site is not None:
            initial["site"] = site.pk
    form = PrefixForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        prefix = form.save()
        messages.success(request, f"Prefix {prefix.prefix} added to {prefix.site.name}.")
        return redirect("prefix-list")
    return render(request, "prefixes/form.html", {"nav": "prefixes", "form": form, "mode": "create"})


@login_required
@require_http_methods(["GET", "POST"])
def prefix_delete(request, pk):
    prefix = get_object_or_404(Prefix.objects.select_related("site"), pk=pk)
    if request.method == "POST":
        label = str(prefix)
        prefix.delete()
        messages.success(request, f"Prefix {label} deleted.")
        return redirect("prefix-list")
    return render(request, "prefixes/confirm_delete.html", {"nav": "prefixes", "prefix": prefix})
