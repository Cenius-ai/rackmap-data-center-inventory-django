"""Device interfaces: add from the device page, guarded delete."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ..forms import InterfaceForm
from ..models import Device, Interface
from .devices import device_detail_context


@login_required
@require_POST
def interface_create(request, pk):
    device = get_object_or_404(Device.objects.select_related("rack__site"), pk=pk)
    form = InterfaceForm(request.POST)
    if form.is_valid():
        interface = form.save(commit=False)
        interface.device = device
        try:
            # The device is assigned after form validation, so the (device, name)
            # uniqueness rule has to be re-checked against the real owner.
            interface.full_clean()
        except ValidationError as exc:
            for field, messages_for_field in exc.message_dict.items():
                target = None if field == "__all__" else field
                for text in messages_for_field:
                    form.add_error(target, text)
        else:
            interface.save()
            messages.success(request, f"Interface “{interface.name}” added to {device.name}.")
            return redirect("device-detail", pk=device.pk)

    messages.error(request, "The interface could not be saved — check the highlighted field.")
    return render(
        request,
        "devices/detail.html",
        device_detail_context(device, interface_form=form),
        status=400,
    )


@login_required
@require_POST
def interface_delete(request, pk):
    interface = get_object_or_404(Interface.objects.select_related("device"), pk=pk)
    device = interface.device
    cable = interface.cable
    if cable is not None:
        messages.error(
            request,
            f"{interface.device.name}:{interface.name} still terminates a cable ({cable}). "
            "Delete that cable first.",
        )
        return redirect("device-detail", pk=device.pk)
    name = interface.name
    interface.delete()
    messages.success(request, f"Interface “{name}” removed from {device.name}.")
    return redirect("device-detail", pk=device.pk)
