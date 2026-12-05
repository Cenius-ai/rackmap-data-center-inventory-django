"""Domain models for Rackmap: sites, racks, devices, interfaces, cables, prefixes."""
from __future__ import annotations

import ipaddress
from typing import Iterable

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

HEX_COLOUR_RE = r"^#[0-9a-fA-F]{6}$"


def unique_slug(instance_slug: str, *, model, field: str = "slug") -> str:
    """Return a slug that is free within `model`, suffixing -2, -3, ... as needed."""
    base = instance_slug or "item"
    candidate, counter = base, 1
    while model.objects.filter(**{field: candidate}).exists():
        counter += 1
        candidate = f"{base}-{counter}"
    return candidate


def normalize_prefix(value: str) -> str:
    """Canonicalise a CIDR block; raises ValidationError for anything invalid."""
    try:
        network = ipaddress.ip_network(str(value).strip(), strict=False)
    except ValueError as exc:
        raise ValidationError("Enter a valid CIDR block, for example 10.20.0.0/24.") from exc
    return str(network)


class Site(models.Model):
    STATUS_ACTIVE = "active"
    STATUS_PLANNED = "planned"
    STATUS_RETIRED = "retired"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_PLANNED, "Planned"),
        (STATUS_RETIRED, "Retired"),
    ]

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    region = models.CharField(max_length=80, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(slugify(self.name), model=Site)
        super().save(*args, **kwargs)

    @property
    def rack_count(self) -> int:
        return self.racks.count()

    @property
    def device_count(self) -> int:
        return Device.objects.filter(rack__site=self).count()


class Rack(models.Model):
    site = models.ForeignKey(Site, on_delete=models.PROTECT, related_name="racks")
    name = models.CharField(max_length=80)
    row = models.CharField(max_length=40, blank=True)
    unit_capacity = models.PositiveIntegerField(
        default=42, validators=[MinValueValidator(1)], help_text="Number of rack units (U)."
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["site__name", "name"]
        unique_together = [("site", "name")]

    def __str__(self) -> str:
        return f"{self.site.name} · {self.name}"

    @property
    def device_count(self) -> int:
        return self.devices.count()

    def occupied_units(self) -> set[int]:
        units: set[int] = set()
        for device in self.devices.all():
            units.update(range(device.position, device.position + device.height))
        return units

    @property
    def used_units(self) -> int:
        return len(self.occupied_units())

    @property
    def occupancy_percent(self) -> int:
        if not self.unit_capacity:
            return 0
        return round(self.used_units * 100 / self.unit_capacity)


class Device(models.Model):
    ROLE_SERVER = "server"
    ROLE_SWITCH = "switch"
    ROLE_ROUTER = "router"
    ROLE_FIREWALL = "firewall"
    ROLE_PDU = "pdu"
    ROLE_PATCH_PANEL = "patch-panel"
    ROLE_STORAGE = "storage"
    ROLE_OTHER = "other"
    ROLE_CHOICES = [
        (ROLE_SERVER, "Server"),
        (ROLE_SWITCH, "Switch"),
        (ROLE_ROUTER, "Router"),
        (ROLE_FIREWALL, "Firewall"),
        (ROLE_PDU, "PDU"),
        (ROLE_PATCH_PANEL, "Patch panel"),
        (ROLE_STORAGE, "Storage"),
        (ROLE_OTHER, "Other"),
    ]

    FACE_FRONT = "front"
    FACE_REAR = "rear"
    FACE_CHOICES = [(FACE_FRONT, "Front"), (FACE_REAR, "Rear")]

    STATUS_ACTIVE = "active"
    STATUS_PLANNED = "planned"
    STATUS_OFFLINE = "offline"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_PLANNED, "Planned"),
        (STATUS_OFFLINE, "Offline"),
    ]

    rack = models.ForeignKey(Rack, on_delete=models.PROTECT, related_name="devices")
    name = models.CharField(max_length=80)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_SERVER)
    manufacturer = models.CharField(max_length=80, blank=True)
    model = models.CharField(max_length=120, blank=True)
    position = models.PositiveIntegerField(
        validators=[MinValueValidator(1)], help_text="Starting unit, counted from the bottom (U1)."
    )
    height = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)], help_text="Height in rack units."
    )
    face = models.CharField(max_length=6, choices=FACE_CHOICES, default=FACE_FRONT)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    serial = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["rack__site__name", "rack__name", "-position"]
        unique_together = [("rack", "name")]

    def __str__(self) -> str:
        return self.name

    @property
    def top_unit(self) -> int:
        return self.position + self.height - 1

    @property
    def u_range(self) -> str:
        if self.height == 1:
            return f"U{self.position}"
        return f"U{self.position}–U{self.top_unit}"

    @property
    def role_slug(self) -> str:
        return self.role.replace("-", "")

    def clean(self) -> None:
        super().clean()
        if self.position is None or self.height is None:
            return
        if self.position < 1:
            raise ValidationError({"position": "Starting unit must be 1 or greater."})
        if self.height < 1:
            raise ValidationError({"height": "Height must be at least 1U."})
        if self.rack_id is None:
            return
        top = self.top_unit
        if top > self.rack.unit_capacity:
            raise ValidationError(
                {
                    "position": (
                        f"{self.u_range} does not fit: {self.rack.name} is {self.rack.unit_capacity}U "
                        f"tall, so the highest usable unit is U{self.rack.unit_capacity}."
                    )
                }
            )
        others = Device.objects.filter(rack_id=self.rack_id).exclude(pk=self.pk)
        conflicts = [d for d in others if d.position <= top and self.position <= d.top_unit]
        if conflicts:
            names = ", ".join(f"{d.name} ({d.u_range})" for d in sorted(conflicts, key=lambda d: d.position))
            shared: set[int] = set()
            for device in conflicts:
                shared.update(
                    set(range(device.position, device.top_unit + 1))
                    & set(range(self.position, top + 1))
                )
            unit_list = ", ".join(f"U{u}" for u in sorted(shared))
            raise ValidationError(
                {
                    "position": (
                        f"Overlaps {names} in {self.rack.name}. "
                        f"Conflicting units: {unit_list}. Choose a free range."
                    )
                }
            )

    @property
    def cable_count(self) -> int:
        return Cable.objects.filter(
            models.Q(a_interface__device=self) | models.Q(b_interface__device=self)
        ).count()


class Interface(models.Model):
    TYPE_1000BASE_T = "1000base-t"
    TYPE_10GBASE_SR = "10gbase-sr"
    TYPE_SFP_PLUS = "sfp+"
    TYPE_SFP28 = "sfp28"
    TYPE_CONSOLE = "console"
    TYPE_POWER = "power"
    TYPE_OTHER = "other"
    TYPE_CHOICES = [
        (TYPE_1000BASE_T, "1000BASE-T"),
        (TYPE_10GBASE_SR, "10GBASE-SR"),
        (TYPE_SFP_PLUS, "SFP+"),
        (TYPE_SFP28, "SFP28"),
        (TYPE_CONSOLE, "Console"),
        (TYPE_POWER, "Power"),
        (TYPE_OTHER, "Other"),
    ]

    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name="interfaces")
    name = models.CharField(max_length=60)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_1000BASE_T)
    mgmt_only = models.BooleanField(default=False)
    description = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["device__name", "name"]
        unique_together = [("device", "name")]

    def __str__(self) -> str:
        return f"{self.device.name}:{self.name}"

    @property
    def cable(self) -> "Cable | None":
        """The single cable terminating on this interface, if any."""
        return self.cable_a.first() or self.cable_b.first()

    @property
    def peer_interface(self) -> "Interface | None":
        cable = self.cable
        if cable is None:
            return None
        return cable.b_interface if cable.a_interface_id == self.pk else cable.a_interface


class Cable(models.Model):
    TYPE_CAT6 = "cat6"
    TYPE_CAT6A = "cat6a"
    TYPE_OS2 = "fiber-os2"
    TYPE_OM4 = "fiber-om4"
    TYPE_DAC = "dac"
    TYPE_POWER = "power"
    TYPE_CHOICES = [
        (TYPE_CAT6, "Cat6"),
        (TYPE_CAT6A, "Cat6a"),
        (TYPE_OS2, "Fiber OS2"),
        (TYPE_OM4, "Fiber OM4"),
        (TYPE_DAC, "DAC"),
        (TYPE_POWER, "Power"),
    ]

    STATUS_CONNECTED = "connected"
    STATUS_PLANNED = "planned"
    STATUS_CHOICES = [(STATUS_CONNECTED, "Connected"), (STATUS_PLANNED, "Planned")]

    a_interface = models.ForeignKey(Interface, on_delete=models.CASCADE, related_name="cable_a")
    b_interface = models.ForeignKey(Interface, on_delete=models.CASCADE, related_name="cable_b")
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_CAT6A)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_CONNECTED)
    label = models.CharField(max_length=80, blank=True)
    color = models.CharField(
        max_length=7, blank=True, help_text="Optional swatch colour, e.g. #3faff3.",
        default="",
    )
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.a_interface} ↔ {self.b_interface}"

    def clean(self) -> None:
        super().clean()
        a, b = self.a_interface, self.b_interface
        if a is None or b is None:
            return
        if a.pk == b.pk:
            raise ValidationError("A cable needs two different interfaces.")
        ends: Iterable[tuple[str, Interface | None]] = (("a_interface", a), ("b_interface", b))
        for field, interface in ends:
            existing = interface.cable
            if existing is not None and existing.pk != self.pk:
                raise ValidationError(
                    {
                        field: (
                            f"{interface.device.name}:{interface.name} already has a cable "
                            f"({existing}). An interface accepts one cable end — remove that cable first."
                        )
                    }
                )

    def other_end(self, interface: Interface) -> Interface:
        return self.b_interface if interface.pk == self.a_interface_id else self.a_interface


class Prefix(models.Model):
    STATUS_ACTIVE = "active"
    STATUS_RESERVED = "reserved"
    STATUS_PLANNED = "planned"
    STATUS_DEPRECATED = "deprecated"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_RESERVED, "Reserved"),
        (STATUS_PLANNED, "Planned"),
        (STATUS_DEPRECATED, "Deprecated"),
    ]

    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="prefixes")
    prefix = models.CharField(max_length=64, help_text="CIDR block, e.g. 10.20.0.0/24.")
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    description = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["site__name", "prefix"]
        unique_together = [("site", "prefix")]
        verbose_name_plural = "prefixes"

    def __str__(self) -> str:
        return f"{self.prefix} ({self.site.name})"

    def clean(self) -> None:
        super().clean()
        if not self.prefix:
            return
        try:
            self.prefix = normalize_prefix(self.prefix)
        except ValidationError as exc:
            raise ValidationError({"prefix": exc.messages[0]}) from exc

    def save(self, *args, **kwargs):
        if self.prefix:
            try:
                self.prefix = normalize_prefix(self.prefix)
            except ValidationError:
                pass  # leave the raw value for full_clean() to report
        super().save(*args, **kwargs)

    @property
    def version(self) -> str:
        return "IPv6" if ":" in self.prefix else "IPv4"
