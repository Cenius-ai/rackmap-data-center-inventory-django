"""Forms for Rackmap. Every input path goes through one of these."""
from __future__ import annotations

import re

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Cable, Device, Interface, Prefix, Rack, Site, normalize_prefix

USERNAME_RE = re.compile(r"^[A-Za-z0-9_-]{3,30}$")


class SignupForm(UserCreationForm):
    """Account creation that keeps usernames to a safe charset."""

    class Meta:
        model = User
        fields = ("username",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"autocomplete": "username", "autofocus": True, "placeholder": "netops"}
        )
        self.fields["password1"].widget.attrs.update({"autocomplete": "new-password"})
        self.fields["password2"].widget.attrs.update({"autocomplete": "new-password"})
        self.fields["username"].help_text = "3–30 characters: letters, digits, hyphen or underscore."

    def clean_username(self) -> str:
        username = (self.cleaned_data.get("username") or "").strip()
        if not USERNAME_RE.match(username):
            raise forms.ValidationError(
                "Use 3–30 letters, digits, hyphens or underscores — no spaces or symbols."
            )
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("That username is already taken.")
        return username


class SiteForm(forms.ModelForm):
    class Meta:
        model = Site
        fields = ("name", "status", "region", "description")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Amsterdam AM5", "autofocus": True}),
            "region": forms.TextInput(attrs={"placeholder": "eu-west"}),
            "description": forms.Textarea(attrs={"rows": 3, "placeholder": "Hall, cage and access notes"}),
        }
        error_messages = {"name": {"required": "A site needs a name."}}

    def clean_name(self) -> str:
        name = (self.cleaned_data.get("name") or "").strip()
        if not name:
            raise forms.ValidationError("A site needs a name.")
        return name


class RackForm(forms.ModelForm):
    class Meta:
        model = Rack
        fields = ("site", "name", "row", "unit_capacity", "description")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "AM5-R01", "autofocus": True}),
            "row": forms.TextInput(attrs={"placeholder": "Row A"}),
            "unit_capacity": forms.NumberInput(attrs={"min": 1, "max": 100, "step": 1}),
            "description": forms.Textarea(attrs={"rows": 2}),
        }
        error_messages = {
            "name": {"required": "A rack needs a name."},
            "unit_capacity": {
                "required": "A rack needs at least one rack unit.",
                "invalid": "Enter a whole number of rack units, e.g. 42.",
            },
            "site": {"required": "Choose the site this rack lives in."},
        }

    def clean_unit_capacity(self) -> int:
        capacity = self.cleaned_data.get("unit_capacity")
        if capacity is None or capacity < 1:
            raise forms.ValidationError("A rack needs at least one rack unit.")
        return capacity


class DeviceForm(forms.ModelForm):
    class Meta:
        model = Device
        fields = (
            "rack", "name", "role", "manufacturer", "model",
            "position", "height", "face", "status", "serial",
        )
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "CORE-SW-01", "autofocus": True}),
            "manufacturer": forms.TextInput(attrs={"placeholder": "Cisco"}),
            "model": forms.TextInput(attrs={"placeholder": "Nexus 9336C-FX2"}),
            "position": forms.NumberInput(attrs={"min": 1, "step": 1}),
            "height": forms.NumberInput(attrs={"min": 1, "max": 48, "step": 1}),
            "serial": forms.TextInput(attrs={"placeholder": "FDO2214R0AB"}),
        }
        error_messages = {
            "name": {"required": "A device needs a name."},
            "rack": {"required": "Choose the rack this device is mounted in."},
            "position": {"required": "Enter the starting unit, e.g. 10."},
            "height": {"required": "Enter the height in rack units, e.g. 1."},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["rack"].queryset = Rack.objects.select_related("site").order_by("site__name", "name")
        self.fields["position"].help_text = "Lowest unit the device occupies, counted from U1."
        self.fields["height"].help_text = "The units in this range must be free in the chosen rack."

    def clean_name(self) -> str:
        name = (self.cleaned_data.get("name") or "").strip()
        if not name:
            raise forms.ValidationError("A device needs a name.")
        return name


class InterfaceForm(forms.ModelForm):
    class Meta:
        model = Interface
        fields = ("name", "type", "mgmt_only", "description")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "eth0", "autofocus": True}),
            "description": forms.TextInput(attrs={"placeholder": "Uplink to core"}),
        }
        error_messages = {
            "name": {
                "required": "An interface needs a name, for example eth0.",
                "unique_together": "This device already has an interface with that name.",
            }
        }

    def clean_name(self) -> str:
        name = (self.cleaned_data.get("name") or "").strip()
        if not name:
            raise forms.ValidationError("An interface needs a name, for example eth0.")
        return name


class CableForm(forms.ModelForm):
    class Meta:
        model = Cable
        fields = ("a_interface", "b_interface", "type", "status", "label", "color")
        widgets = {
            "label": forms.TextInput(attrs={"placeholder": "UPLINK-A"}),
            "color": forms.TextInput(attrs={"placeholder": "#3faff3", "type": "color"}),
        }
        error_messages = {
            "a_interface": {"required": "Choose the A-side interface."},
            "b_interface": {"required": "Choose the B-side interface."},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        interfaces = Interface.objects.select_related("device", "device__rack").order_by(
            "device__name", "name"
        )
        for field in ("a_interface", "b_interface"):
            self.fields[field].queryset = interfaces
            self.fields[field].help_text = "Interfaces are grouped by device."

    def clean_color(self) -> str:
        colour = (self.cleaned_data.get("color") or "").strip()
        if colour and not re.match(r"^#[0-9a-fA-F]{6}$", colour):
            raise forms.ValidationError("Use a six-digit hex colour such as #3faff3.")
        return colour.lower()


class PrefixForm(forms.ModelForm):
    class Meta:
        model = Prefix
        fields = ("site", "prefix", "status", "description")
        widgets = {
            "prefix": forms.TextInput(attrs={"placeholder": "10.20.0.0/24", "autofocus": True}),
            "description": forms.TextInput(attrs={"placeholder": "Server VLAN"}),
        }
        error_messages = {
            "prefix": {"required": "Enter a CIDR block, for example 10.20.0.0/24."},
            "site": {"required": "Choose the site that owns this prefix."},
        }

    def clean_prefix(self) -> str:
        value = (self.cleaned_data.get("prefix") or "").strip()
        if not value:
            raise forms.ValidationError("Enter a CIDR block, for example 10.20.0.0/24.")
        try:
            return normalize_prefix(value)
        except forms.ValidationError:
            raise
        except Exception:  # pragma: no cover - normalize_prefix already validates
            raise forms.ValidationError("Enter a valid CIDR block, for example 10.20.0.0/24.")
