"""Rack elevation geometry, shared by the rack view and the test suite."""
from __future__ import annotations

from typing import Iterable

from .models import Device, Rack


def build_elevation(rack: Rack, devices: Iterable[Device]) -> list[dict]:
    """One row per rack unit, highest unit first, with the occupying device.

    Each row carries the flags the template needs to draw a multi-unit device as
    a single block: `is_top` marks the highest unit of the device, `is_bottom`
    the lowest, and `continues` marks the middle units.
    """
    occupancy: dict[int, Device] = {}
    for device in devices:
        for unit in range(device.position, device.position + device.height):
            occupancy.setdefault(unit, device)

    rows: list[dict] = []
    for unit in range(rack.unit_capacity, 0, -1):
        device = occupancy.get(unit)
        rows.append(
            {
                "unit": unit,
                "device": device,
                "is_top": device is not None and unit == device.top_unit,
                "is_bottom": device is not None and unit == device.position,
                "is_shared": device is not None and device.height > 1,
            }
        )
    return rows


def occupancy_summary(rack: Rack, devices: Iterable[Device]) -> dict:
    used = sum(device.height for device in devices)
    capacity = rack.unit_capacity or 1
    return {
        "used": used,
        "free": max(rack.unit_capacity - used, 0),
        "percent": round(used * 100 / capacity),
    }
