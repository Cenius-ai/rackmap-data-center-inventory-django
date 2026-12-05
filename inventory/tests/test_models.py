"""Model-level rules: U placement, CIDR validation and cable guards."""
from django.core.exceptions import ValidationError
from django.test import TestCase

from inventory.models import Cable, Device, Interface, Prefix, Rack, Site, normalize_prefix


class ElevationModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.site = Site.objects.create(name="Test Hall", region="eu-test")
        cls.rack = Rack.objects.create(site=cls.site, name="T-R01", unit_capacity=42)

    def test_site_slug_is_derived_and_unique(self):
        other = Site.objects.create(name="Test Hall")
        self.assertEqual(self.site.slug, "test-hall")
        self.assertEqual(other.slug, "test-hall-2")

    def test_device_range_and_overlap_validation(self):
        Device.objects.create(rack=self.rack, name="SW-01", position=10, height=2)
        overlapping = Device(rack=self.rack, name="SW-02", position=11, height=1)
        with self.assertRaises(ValidationError) as ctx:
            overlapping.full_clean()
        message = str(ctx.exception)
        self.assertIn("Overlaps", message)
        self.assertIn("SW-01", message)
        self.assertIn("U11", message)

    def test_device_must_fit_inside_rack(self):
        tall = Device(rack=self.rack, name="TALL-01", position=42, height=4)
        with self.assertRaises(ValidationError) as ctx:
            tall.full_clean()
        self.assertIn("does not fit", str(ctx.exception))

    def test_device_at_top_of_rack_is_allowed(self):
        device = Device(rack=self.rack, name="TOP-01", position=41, height=2)
        device.full_clean()
        device.save()
        self.assertEqual(device.u_range, "U41–U42")

    def test_adjacent_ranges_do_not_collide(self):
        Device.objects.create(rack=self.rack, name="A", position=10, height=2)
        neighbour = Device(rack=self.rack, name="B", position=12, height=2)
        neighbour.full_clean()  # must not raise


class CableModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.site = Site.objects.create(name="Cable Hall")
        cls.rack = Rack.objects.create(site=cls.site, name="C-R01")
        cls.device_a = Device.objects.create(rack=cls.rack, name="SW-A", position=10, height=1)
        cls.device_b = Device.objects.create(rack=cls.rack, name="SRV-B", position=12, height=1)
        cls.iface_a = Interface.objects.create(device=cls.device_a, name="eth0")
        cls.iface_a2 = Interface.objects.create(device=cls.device_a, name="eth1")
        cls.iface_b = Interface.objects.create(device=cls.device_b, name="eno1")

    def test_cable_cannot_join_an_interface_to_itself(self):
        cable = Cable(a_interface=self.iface_a, b_interface=self.iface_a)
        with self.assertRaises(ValidationError):
            cable.full_clean()

    def test_interface_accepts_only_one_cable_end(self):
        Cable.objects.create(a_interface=self.iface_a, b_interface=self.iface_b)
        second = Cable(a_interface=self.iface_a, b_interface=self.iface_a2)
        with self.assertRaises(ValidationError) as ctx:
            second.full_clean()
        self.assertIn("already has a cable", str(ctx.exception))

    def test_deleting_device_removes_its_interfaces_and_cables(self):
        Cable.objects.create(a_interface=self.iface_a, b_interface=self.iface_b)
        self.device_a.delete()
        self.assertEqual(Cable.objects.count(), 0)
        self.assertEqual(Interface.objects.filter(pk=self.iface_a.pk).count(), 0)
        # The far end survives and is free again.
        self.iface_b.refresh_from_db()
        self.assertIsNone(self.iface_b.cable)


class PrefixModelTests(TestCase):
    def test_cidr_is_canonicalised(self):
        self.assertEqual(normalize_prefix("10.20.0.5/24"), "10.20.0.0/24")

    def test_impossible_mask_is_rejected(self):
        with self.assertRaises(ValidationError):
            normalize_prefix("10.20.0.0/33")

    def test_prefix_model_validates_on_full_clean(self):
        site = Site.objects.create(name="Prefix Hall")
        prefix = Prefix(site=site, prefix="not-a-cidr")
        with self.assertRaises(ValidationError):
            prefix.full_clean()
