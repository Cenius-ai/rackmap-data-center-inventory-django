"""Idempotent demo inventory.

`python3 manage.py seed_demo` fills an empty database with a believable
three-site data center: racks, devices with real U positions, interfaces,
cables and per-site prefixes. Re-running it never duplicates a row.
"""
from __future__ import annotations

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from inventory.models import Cable, Device, Interface, Prefix, Rack, Site

DEMO_USERNAME = "cenius"
DEMO_EMAIL = "cenius@cenius.ai"
DEMO_PASSWORD = "cenius"

# Interfaces generated from the device role, so the dataset stays readable.
INTERFACES_BY_ROLE: dict[str, list[tuple[str, str, bool]]] = {
    Device.ROLE_SWITCH: [
        ("eth0", Interface.TYPE_SFP_PLUS, False),
        ("eth1", Interface.TYPE_SFP_PLUS, False),
        ("eth2", Interface.TYPE_SFP_PLUS, False),
        ("eth3", Interface.TYPE_SFP_PLUS, False),
        ("mgmt0", Interface.TYPE_1000BASE_T, True),
    ],
    Device.ROLE_ROUTER: [
        ("xe-0/0/0", Interface.TYPE_SFP_PLUS, False),
        ("xe-0/0/1", Interface.TYPE_SFP_PLUS, False),
        ("mgmt", Interface.TYPE_1000BASE_T, True),
    ],
    Device.ROLE_FIREWALL: [
        ("port1", Interface.TYPE_1000BASE_T, False),
        ("port2", Interface.TYPE_1000BASE_T, False),
        ("mgmt", Interface.TYPE_1000BASE_T, True),
    ],
    Device.ROLE_SERVER: [
        ("eno1", Interface.TYPE_10GBASE_SR, False),
        ("eno2", Interface.TYPE_10GBASE_SR, False),
        ("ipmi", Interface.TYPE_1000BASE_T, True),
    ],
    Device.ROLE_STORAGE: [
        ("ct0.eth0", Interface.TYPE_10GBASE_SR, False),
        ("ct1.eth0", Interface.TYPE_10GBASE_SR, False),
        ("mgmt", Interface.TYPE_1000BASE_T, True),
    ],
    Device.ROLE_PDU: [("network", Interface.TYPE_1000BASE_T, True)],
    Device.ROLE_PATCH_PANEL: [
        ("port-01", Interface.TYPE_1000BASE_T, False),
        ("port-02", Interface.TYPE_1000BASE_T, False),
        ("port-03", Interface.TYPE_1000BASE_T, False),
        ("port-04", Interface.TYPE_1000BASE_T, False),
    ],
    Device.ROLE_OTHER: [("eno1", Interface.TYPE_10GBASE_SR, False)],
}

SITES: list[dict] = [
    {
        "name": "Amsterdam AM5",
        "slug": "amsterdam-am5",
        "status": Site.STATUS_ACTIVE,
        "region": "eu-west",
        "description": "Primary colocation hall, cage 14B. Rows A and B, 42U frames.",
        "racks": [
            {
                "name": "AM5-R01",
                "row": "Row A",
                "unit_capacity": 42,
                "description": "Network core and edge hardware.",
                "devices": [
                    ("MGT-SW-01", Device.ROLE_SWITCH, "Cisco", "Catalyst 9200L-24P", 42, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "FOC2231Y0A1"),
                    ("CORE-SW-01", Device.ROLE_SWITCH, "Cisco", "Nexus 9336C-FX2", 40, 2, Device.FACE_FRONT, Device.STATUS_ACTIVE, "FDO2318R0KM"),
                    ("CORE-SW-02", Device.ROLE_SWITCH, "Cisco", "Nexus 9336C-FX2", 38, 2, Device.FACE_FRONT, Device.STATUS_ACTIVE, "FDO2318R0KN"),
                    ("EDGE-RTR-01", Device.ROLE_ROUTER, "Juniper", "MX204", 35, 2, Device.FACE_FRONT, Device.STATUS_ACTIVE, "JN12B7FA9C2"),
                    ("FW-01", Device.ROLE_FIREWALL, "Palo Alto", "PA-3220", 32, 2, Device.FACE_FRONT, Device.STATUS_ACTIVE, "PA3220-9K41"),
                    ("PDU-A", Device.ROLE_PDU, "APC", "AP8886", 2, 1, Device.FACE_REAR, Device.STATUS_ACTIVE, "APC8886-4471"),
                    ("PDU-B", Device.ROLE_PDU, "APC", "AP8886", 1, 1, Device.FACE_REAR, Device.STATUS_ACTIVE, "APC8886-4472"),
                ],
            },
            {
                "name": "AM5-R02",
                "row": "Row A",
                "unit_capacity": 42,
                "description": "Virtualisation cluster and primary storage.",
                "devices": [
                    ("ESX-01", Device.ROLE_SERVER, "Dell", "PowerEdge R650", 40, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "CN0H7G3-2101"),
                    ("ESX-02", Device.ROLE_SERVER, "Dell", "PowerEdge R650", 39, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "CN0H7G3-2102"),
                    ("ESX-03", Device.ROLE_SERVER, "Dell", "PowerEdge R650", 38, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "CN0H7G3-2103"),
                    ("ESX-04", Device.ROLE_SERVER, "Dell", "PowerEdge R6515", 37, 1, Device.FACE_FRONT, Device.STATUS_OFFLINE, "CN0H7G3-2104"),
                    ("SAN-01", Device.ROLE_STORAGE, "Pure Storage", "FlashArray//X20", 30, 3, Device.FACE_FRONT, Device.STATUS_ACTIVE, "PURX20-8811"),
                ],
            },
            {
                "name": "AM5-R03",
                "row": "Row B",
                "unit_capacity": 42,
                "description": "Top-of-rack switching and copper patching.",
                "devices": [
                    ("TOR-SW-01", Device.ROLE_SWITCH, "Arista", "7050SX3-48YC8", 42, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "JPE2241A01"),
                    ("TOR-SW-02", Device.ROLE_SWITCH, "Arista", "7050SX3-48YC8", 41, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "JPE2241A02"),
                    ("PATCH-01", Device.ROLE_PATCH_PANEL, "Panduit", "Opticom 24-port", 20, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, ""),
                    ("PATCH-02", Device.ROLE_PATCH_PANEL, "Panduit", "Opticom 24-port", 19, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, ""),
                ],
            },
            {
                "name": "AM5-R04",
                "row": "Row B",
                "unit_capacity": 24,
                "description": "Out-of-band management and CCTV recording.",
                "devices": [
                    ("HOME-RTR-01", Device.ROLE_ROUTER, "Ubiquiti", "UDM-Pro", 24, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "UDMP-7741"),
                    ("NVR-01", Device.ROLE_OTHER, "Synology", "RS1221+", 20, 2, Device.FACE_FRONT, Device.STATUS_ACTIVE, "SYN1221-3390"),
                ],
            },
        ],
    },
    {
        "name": "Frankfurt FR2",
        "slug": "frankfurt-fr2",
        "status": Site.STATUS_ACTIVE,
        "region": "eu-central",
        "description": "Disaster-recovery hall. Replicates AM5 nightly.",
        "racks": [
            {
                "name": "FR2-R01",
                "row": "Row A",
                "unit_capacity": 42,
                "description": "DR network core.",
                "devices": [
                    ("CORE-SW-01", Device.ROLE_SWITCH, "Cisco", "Nexus 93180YC-FX", 42, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "FDO2412P0AA"),
                    ("CORE-SW-02", Device.ROLE_SWITCH, "Cisco", "Nexus 93180YC-FX", 41, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "FDO2412P0AB"),
                    ("FW-01", Device.ROLE_FIREWALL, "Fortinet", "FortiGate 200F", 38, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "FGT200F-2231"),
                    ("PDU-A", Device.ROLE_PDU, "APC", "AP8886", 1, 1, Device.FACE_REAR, Device.STATUS_ACTIVE, "APC8886-5511"),
                ],
            },
            {
                "name": "FR2-R02",
                "row": "Row A",
                "unit_capacity": 42,
                "description": "DR compute and backup storage.",
                "devices": [
                    ("ESX-01", Device.ROLE_SERVER, "HPE", "ProLiant DL380 Gen10", 42, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "HPE380-9011"),
                    ("ESX-02", Device.ROLE_SERVER, "HPE", "ProLiant DL380 Gen10", 41, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "HPE380-9012"),
                    ("ESX-03", Device.ROLE_SERVER, "HPE", "ProLiant DL380 Gen10", 40, 1, Device.FACE_FRONT, Device.STATUS_OFFLINE, "HPE380-9013"),
                    ("SAN-01", Device.ROLE_STORAGE, "NetApp", "AFF A250", 30, 2, Device.FACE_FRONT, Device.STATUS_ACTIVE, "NTA250-6650"),
                ],
            },
            {
                "name": "FR2-R03",
                "row": "Row B",
                "unit_capacity": 42,
                "description": "Copper patching for the DR rows.",
                "devices": [
                    ("TOR-SW-01", Device.ROLE_SWITCH, "Arista", "7050CX3-32S", 42, 1, Device.FACE_FRONT, Device.STATUS_ACTIVE, "JPE2338B11"),
                    ("PATCH-01", Device.ROLE_PATCH_PANEL, "Panduit", "Opticom 24-port", 10, 1, Device.FACE_FRONT, Device.STATUS_PLANNED, ""),
                ],
            },
        ],
    },
    {
        "name": "Austin AT1",
        "slug": "austin-at1",
        "status": Site.STATUS_PLANNED,
        "region": "us-south",
        "description": "New US edge POP. Hardware staged, cabling not yet run.",
        "racks": [
            {
                "name": "AT1-R01",
                "row": "Row A",
                "unit_capacity": 42,
                "description": "Edge router and single top-of-rack switch.",
                "devices": [
                    ("EDGE-RTR-01", Device.ROLE_ROUTER, "Juniper", "MX204", 42, 1, Device.FACE_FRONT, Device.STATUS_PLANNED, "JN12C1GA001"),
                    ("TOR-SW-01", Device.ROLE_SWITCH, "Arista", "7050SX3-48YC8", 41, 1, Device.FACE_FRONT, Device.STATUS_PLANNED, "JPE2402C01"),
                ],
            },
        ],
    },
]

# (site_slug, rack, device, interface) ↔ (site_slug, rack, device, interface)
CABLES: list[tuple[tuple, tuple, str, str, str, str]] = [
    (("amsterdam-am5", "AM5-R01", "CORE-SW-01", "eth0"), ("amsterdam-am5", "AM5-R02", "ESX-01", "eno1"), Cable.TYPE_CAT6A, Cable.STATUS_CONNECTED, "UPLINK-ESX01", "#3faff3"),
    (("amsterdam-am5", "AM5-R01", "CORE-SW-01", "eth1"), ("amsterdam-am5", "AM5-R02", "ESX-02", "eno1"), Cable.TYPE_CAT6A, Cable.STATUS_CONNECTED, "UPLINK-ESX02", ""),
    (("amsterdam-am5", "AM5-R01", "CORE-SW-02", "eth0"), ("amsterdam-am5", "AM5-R02", "ESX-03", "eno1"), Cable.TYPE_CAT6A, Cable.STATUS_CONNECTED, "UPLINK-ESX03", ""),
    (("amsterdam-am5", "AM5-R01", "CORE-SW-02", "eth1"), ("amsterdam-am5", "AM5-R02", "ESX-04", "eno1"), Cable.TYPE_CAT6A, Cable.STATUS_PLANNED, "UPLINK-ESX04", ""),
    (("amsterdam-am5", "AM5-R01", "CORE-SW-01", "eth2"), ("amsterdam-am5", "AM5-R02", "SAN-01", "ct0.eth0"), Cable.TYPE_OM4, Cable.STATUS_CONNECTED, "ISL-SAN01", "#9a9fa5"),
    (("amsterdam-am5", "AM5-R01", "MGT-SW-01", "eth0"), ("amsterdam-am5", "AM5-R01", "CORE-SW-01", "mgmt0"), Cable.TYPE_CAT6, Cable.STATUS_CONNECTED, "MGT-CORE01", ""),
    (("amsterdam-am5", "AM5-R01", "EDGE-RTR-01", "xe-0/0/0"), ("amsterdam-am5", "AM5-R01", "FW-01", "port1"), Cable.TYPE_CAT6A, Cable.STATUS_CONNECTED, "WAN-FW01", "#3faff3"),
    (("amsterdam-am5", "AM5-R01", "FW-01", "port2"), ("amsterdam-am5", "AM5-R01", "CORE-SW-01", "eth3"), Cable.TYPE_CAT6A, Cable.STATUS_CONNECTED, "FW-CORE01", ""),
    (("amsterdam-am5", "AM5-R03", "TOR-SW-01", "eth0"), ("amsterdam-am5", "AM5-R03", "PATCH-01", "port-01"), Cable.TYPE_CAT6, Cable.STATUS_CONNECTED, "TOR1-P01", ""),
    (("amsterdam-am5", "AM5-R03", "TOR-SW-02", "eth0"), ("amsterdam-am5", "AM5-R03", "PATCH-02", "port-01"), Cable.TYPE_CAT6, Cable.STATUS_CONNECTED, "TOR2-P02", ""),
    (("amsterdam-am5", "AM5-R01", "CORE-SW-02", "eth2"), ("amsterdam-am5", "AM5-R03", "TOR-SW-01", "eth1"), Cable.TYPE_OM4, Cable.STATUS_CONNECTED, "ISL-TOR1", "#9a9fa5"),
    (("amsterdam-am5", "AM5-R04", "HOME-RTR-01", "xe-0/0/0"), ("amsterdam-am5", "AM5-R04", "NVR-01", "eno1"), Cable.TYPE_CAT6A, Cable.STATUS_CONNECTED, "NVR-UPLINK", ""),
    (("frankfurt-fr2", "FR2-R01", "CORE-SW-01", "eth0"), ("frankfurt-fr2", "FR2-R02", "ESX-01", "eno1"), Cable.TYPE_CAT6A, Cable.STATUS_CONNECTED, "DR-UPLINK-01", ""),
    (("frankfurt-fr2", "FR2-R01", "CORE-SW-01", "eth1"), ("frankfurt-fr2", "FR2-R02", "ESX-02", "eno1"), Cable.TYPE_CAT6A, Cable.STATUS_CONNECTED, "DR-UPLINK-02", ""),
    (("frankfurt-fr2", "FR2-R01", "FW-01", "port2"), ("frankfurt-fr2", "FR2-R01", "CORE-SW-01", "mgmt0"), Cable.TYPE_CAT6, Cable.STATUS_CONNECTED, "DR-MGT", ""),
    (("frankfurt-fr2", "FR2-R01", "CORE-SW-02", "eth0"), ("frankfurt-fr2", "FR2-R02", "SAN-01", "ct0.eth0"), Cable.TYPE_OM4, Cable.STATUS_CONNECTED, "DR-ISL-SAN", "#9a9fa5"),
    (("frankfurt-fr2", "FR2-R03", "TOR-SW-01", "eth0"), ("frankfurt-fr2", "FR2-R03", "PATCH-01", "port-01"), Cable.TYPE_CAT6, Cable.STATUS_PLANNED, "DR-TOR1-P01", ""),
    (("austin-at1", "AT1-R01", "EDGE-RTR-01", "xe-0/0/0"), ("austin-at1", "AT1-R01", "TOR-SW-01", "eth0"), Cable.TYPE_DAC, Cable.STATUS_PLANNED, "AT1-DAC-01", ""),
]

PREFIXES: list[tuple[str, str, str, str]] = [
    ("amsterdam-am5", "10.20.0.0/24", Prefix.STATUS_ACTIVE, "Server VLAN 120"),
    ("amsterdam-am5", "10.20.10.0/24", Prefix.STATUS_ACTIVE, "Management VLAN 110"),
    ("amsterdam-am5", "2001:db8:20::/48", Prefix.STATUS_ACTIVE, "IPv6 server block"),
    ("frankfurt-fr2", "10.30.0.0/24", Prefix.STATUS_ACTIVE, "DR server VLAN 230"),
    ("frankfurt-fr2", "10.30.10.0/24", Prefix.STATUS_RESERVED, "Out-of-band management"),
    ("austin-at1", "10.40.0.0/24", Prefix.STATUS_PLANNED, "Edge POP transit LAN"),
    ("austin-at1", "192.0.2.0/24", Prefix.STATUS_DEPRECATED, "Legacy public test range"),
]


class Command(BaseCommand):
    help = "Create the demo user and a complete, idempotent demo inventory."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete existing inventory rows before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["flush"]:
            self._flush()

        user = self._seed_user()
        sites = self._seed_sites()
        racks = self._seed_racks(sites)
        devices = self._seed_devices(racks)
        interfaces = self._seed_interfaces(devices)
        cables_created = self._seed_cables(interfaces)
        prefixes_created = self._seed_prefixes(sites)

        self.stdout.write(
            self.style.SUCCESS(
                "seed_demo: "
                f"{len(sites)} sites, {len(racks)} racks, {len(devices)} devices, "
                f"{len(interfaces)} interfaces, {cables_created} new cables, "
                f"{prefixes_created} new prefixes. "
                f"Demo login: {DEMO_EMAIL} / {DEMO_PASSWORD}"
            )
        )

    def _flush(self) -> None:
        Cable.objects.all().delete()
        Interface.objects.all().delete()
        Device.objects.all().delete()
        Rack.objects.all().delete()
        Prefix.objects.all().delete()
        Site.objects.all().delete()
        self.stdout.write("seed_demo: inventory flushed")

    def _seed_user(self):
        User = get_user_model()
        user, created = User.objects.get_or_create(
            username=DEMO_USERNAME,
            defaults={"email": DEMO_EMAIL, "is_staff": True, "is_superuser": True},
        )
        user.email = DEMO_EMAIL
        user.is_staff = True
        user.is_superuser = True
        user.set_password(DEMO_PASSWORD)
        user.save()
        if created:
            self.stdout.write(f"seed_demo: created demo user {DEMO_USERNAME}")
        return user

    def _seed_sites(self) -> dict[str, Site]:
        sites: dict[str, Site] = {}
        for entry in SITES:
            site, _ = Site.objects.update_or_create(
                slug=entry["slug"],
                defaults={
                    "name": entry["name"],
                    "status": entry["status"],
                    "region": entry["region"],
                    "description": entry["description"],
                },
            )
            sites[entry["slug"]] = site
        return sites

    def _seed_racks(self, sites: dict[str, Site]) -> dict[tuple[str, str], Rack]:
        racks: dict[tuple[str, str], Rack] = {}
        for entry in SITES:
            site = sites[entry["slug"]]
            for rack_data in entry["racks"]:
                rack, _ = Rack.objects.update_or_create(
                    site=site,
                    name=rack_data["name"],
                    defaults={
                        "row": rack_data["row"],
                        "unit_capacity": rack_data["unit_capacity"],
                        "description": rack_data["description"],
                    },
                )
                racks[(entry["slug"], rack_data["name"])] = rack
        return racks

    def _seed_devices(self, racks: dict[tuple[str, str], Rack]) -> dict[tuple[str, str, str], Device]:
        devices: dict[tuple[str, str, str], Device] = {}
        now = timezone.now()
        index = 0
        for entry in SITES:
            for rack_data in entry["racks"]:
                rack = racks[(entry["slug"], rack_data["name"])]
                for (
                    name, role, manufacturer, model,
                    position, height, face, status, serial,
                ) in rack_data["devices"]:
                    index += 1
                    device, _ = Device.objects.update_or_create(
                        rack=rack,
                        name=name,
                        defaults={
                            "role": role,
                            "manufacturer": manufacturer,
                            "model": model,
                            "position": position,
                            "height": height,
                            "face": face,
                            "status": status,
                            "serial": serial,
                        },
                    )
                    # Spread creation timestamps so "recently added" is meaningful.
                    Device.objects.filter(pk=device.pk).update(
                        created_at=now - timedelta(hours=6 * index)
                    )
                    devices[(entry["slug"], rack_data["name"], name)] = device
        return devices

    def _seed_interfaces(
        self, devices: dict[tuple[str, str, str], Device]
    ) -> dict[tuple[str, str, str, str], Interface]:
        interfaces: dict[tuple[str, str, str, str], Interface] = {}
        for (site_slug, rack_name, device_name), device in devices.items():
            for iface_name, iface_type, mgmt_only in INTERFACES_BY_ROLE.get(device.role, []):
                interface, _ = Interface.objects.get_or_create(
                    device=device,
                    name=iface_name,
                    defaults={"type": iface_type, "mgmt_only": mgmt_only},
                )
                interfaces[(site_slug, rack_name, device_name, iface_name)] = interface
        return interfaces

    def _seed_cables(
        self, interfaces: dict[tuple[str, str, str, str], Interface]
    ) -> int:
        created = 0
        for a_key, b_key, cable_type, status, label, colour in CABLES:
            a_side, b_side = interfaces.get(a_key), interfaces.get(b_key)
            if a_side is None or b_side is None:
                self.stderr.write(f"seed_demo: skipping cable {a_key} ↔ {b_key} (missing interface)")
                continue
            _, was_created = Cable.objects.get_or_create(
                a_interface=a_side,
                b_interface=b_side,
                defaults={"type": cable_type, "status": status, "label": label, "color": colour},
            )
            created += int(was_created)
        return created

    def _seed_prefixes(self, sites: dict[str, Site]) -> int:
        created = 0
        for site_slug, cidr, status, description in PREFIXES:
            _, was_created = Prefix.objects.get_or_create(
                site=sites[site_slug],
                prefix=cidr,
                defaults={"status": status, "description": description},
            )
            created += int(was_created)
        return created
