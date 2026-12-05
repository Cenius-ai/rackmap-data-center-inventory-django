"""Cables: list, connect form, delete."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from ..forms import CableForm
from ..models import Cable


@login_required
def cable_list(request):
    cables = Cable.objects.select_related(
        "a_interface__device", "b_interface__device", "a_interface", "b_interface"
    ).order_by("-created_at", "-pk")
    return render(request, "cables/list.html", {"nav": "cables", "cables": cables})


@login_required
@require_http_methods(["GET", "POST"])
def cable_create(request):
    form = CableForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        cable = form.save()
        messages.success(request, f"Cable added: {cable}.")
        return redirect("cable-list")
    return render(request, "cables/form.html", {"nav": "cables", "form": form, "mode": "create"})


@login_required
@require_http_methods(["GET", "POST"])
def cable_delete(request, pk):
    cable = get_object_or_404(
        Cable.objects.select_related(
            "a_interface__device", "b_interface__device", "a_interface", "b_interface"
        ),
        pk=pk,
    )
    if request.method == "POST":
        endpoints = f"{cable.a_interface} ↔ {cable.b_interface}"
        cable.delete()
        messages.success(request, f"Cable deleted ({endpoints}); both interfaces are free.")
        return redirect("cable-list")
    return render(request, "cables/confirm_delete.html", {"nav": "cables", "cable": cable})
