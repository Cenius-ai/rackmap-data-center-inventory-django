"""Devices: list, detail (with interfaces + cables), create, edit, delete."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from ..forms import DeviceForm, InterfaceForm
from ..models import Cable, Device, Interface, Rack


def device_detail_context(device: Device, interface_form: InterfaceForm | None = None) -> dict:
    """Shared context so the interface view can re-render this page on error."""
    interfaces = list(device.interfaces.order_by("name"))
    cables = Cable.objects.select_related(
        "a_interface__device", "b_interface__device"
    ).filter(Q(a_interface__device=device) | Q(b_interface__device=device))
    cable_by_interface: dict[int, Cable] = {}
    for cable in cables:
        cable_by_interface[cable.a_interface_id] = cable
        cable_by_interface[cable.b_interface_id] = cable
    rows = [
        {
            "interface": interface,
            "cable": cable_by_interface.get(interface.pk),
            "peer": cable_by_interface[interface.pk].other_end(interface)
            if interface.pk in cable_by_interface
            else None,
        }
        for interface in interfaces
    ]
    return {
        "nav": "devices",
        "device": device,
        "interface_rows": rows,
        "interface_form": interface_form or InterfaceForm(),
        "interface_count": len(interfaces),
        "cable_count": len(cables),
    }


@login_required
def device_list(request):
    devices = (
        Device.objects.select_related("rack__site")
        .annotate(interface_total=Count("interfaces", distinct=True))
        .order_by("rack__site__name", "rack__name", "-position")
    )
    role = request.GET.get("role") or ""
    if role:
        devices = devices.filter(role=role)
    return render(
        request,
        "devices/list.html",
        {"nav": "devices", "devices": devices, "role": role, "roles": Device.ROLE_CHOICES},
    )


@login_required
def device_detail(request, pk):
    device = get_object_or_404(Device.objects.select_related("rack__site"), pk=pk)
    return render(request, "devices/detail.html", device_detail_context(device))


def _device_initial(request) -> dict:
    initial = {}
    rack_ref = request.GET.get("rack") or ""
    if rack_ref.isdigit() and Rack.objects.filter(pk=rack_ref).exists():
        initial["rack"] = int(rack_ref)
    position = request.GET.get("position") or ""
    if position.isdigit() and int(position) >= 1:
        initial["position"] = int(position)
    return initial


@login_required
@require_http_methods(["GET", "POST"])
def device_create(request):
    form = DeviceForm(request.POST or None, initial=_device_initial(request))
    if request.method == "POST" and form.is_valid():
        device = form.save()
        messages.success(
            request, f"Device “{device.name}” mounted at {device.u_range} in {device.rack.name}."
        )
        return redirect("rack-detail", pk=device.rack_id)
    return render(
        request,
        "devices/form.html",
        {"nav": "devices", "form": form, "mode": "create"},
    )


@login_required
@require_http_methods(["GET", "POST"])
def device_edit(request, pk):
    device = get_object_or_404(Device.objects.select_related("rack__site"), pk=pk)
    form = DeviceForm(request.POST or None, instance=device)
    if request.method == "POST" and form.is_valid():
        device = form.save()
        messages.success(request, f"Device “{device.name}” updated.")
        return redirect("device-detail", pk=device.pk)
    return render(
        request,
        "devices/form.html",
        {"nav": "devices", "form": form, "mode": "edit", "device": device},
    )


@login_required
@require_http_methods(["GET", "POST"])
def device_delete(request, pk):
    device = get_object_or_404(Device.objects.select_related("rack__site"), pk=pk)
    cables = Cable.objects.select_related("a_interface__device", "b_interface__device").filter(
        Q(a_interface__device=device) | Q(b_interface__device=device)
    )
    if request.method == "POST":
        name, rack_pk = device.name, device.rack_id
        interface_total = device.interfaces.count()
        cable_total = cables.count()
        device.delete()  # cascades interfaces, and the cables that terminate on them
        messages.success(
            request,
            f"Device “{name}” deleted with {interface_total} interface(s) and {cable_total} cable(s).",
        )
        return redirect("rack-detail", pk=rack_pk)
    return render(
        request,
        "devices/confirm_delete.html",
        {"nav": "devices", "device": device, "cables": cables},
    )
