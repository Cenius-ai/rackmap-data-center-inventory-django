"""End-to-end smoke walk: auth, dashboard, every CRUD path and every guard."""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from inventory.models import Cable, Device, Interface, Prefix, Rack, Site

DEMO_EMAIL = "cenius@cenius.ai"
DEMO_PASSWORD = "cenius"


class AuthTests(TestCase):
    def test_anonymous_visitor_is_redirected_and_returned_to_the_page(self):
        response = self.client.get(reverse("dashboard"), follow=True)
        self.assertRedirects(
            response, f"{reverse('login')}?next={reverse('dashboard')}"
        )
        self.assertContains(response, "Demo: cenius@cenius.ai / cenius")

    def test_login_page_shows_the_demo_credentials(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Demo: cenius@cenius.ai / cenius")

    def test_anonymous_post_to_a_delete_url_does_nothing(self):
        site = Site.objects.create(name="Guarded Hall")
        response = self.client.post(reverse("site-delete", args=[site.slug]))
        self.assertIn(response.status_code, (302, 403))
        self.assertTrue(Site.objects.filter(pk=site.pk).exists())

    def test_login_accepts_username_and_email(self):
        from django.core.management import call_command

        call_command("seed_demo", verbosity=0)
        for identifier in ("cenius", DEMO_EMAIL):
            self.client.logout()
            response = self.client.post(
                reverse("login"), {"username": identifier, "password": DEMO_PASSWORD}
            )
            self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)

    def test_wrong_credentials_show_one_non_enumerating_message(self):
        call_command_safe_seed(self)
        bad_user = self.client.post(
            reverse("login"), {"username": "no-such-user", "password": "wrong"}
        )
        bad_pass = self.client.post(
            reverse("login"), {"username": "cenius", "password": "wrong"}
        )
        self.assertEqual(bad_user.status_code, 200)
        expected = b"That username and password did not match an account."
        self.assertContains(bad_user, expected.decode())
        self.assertContains(bad_pass, expected.decode())
        # The typed username is echoed back, but the message never says which field failed.
        self.assertNotContains(bad_user, "no such user")
        self.assertNotContains(bad_user, "password is incorrect")

    def test_signup_creates_account_and_signs_in(self):
        response = self.client.post(
            reverse("signup"),
            {"username": "netops", "password1": "rack-unit-42", "password2": "rack-unit-42"},
        )
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        self.assertTrue(User.objects.filter(username="netops").exists())
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_signup_rejects_mismatched_passwords_and_keeps_the_username(self):
        response = self.client.post(
            reverse("signup"),
            {"username": "netops", "password1": "rack-unit-42", "password2": "different"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "value=\"netops\"")
        self.assertFalse(User.objects.filter(username="netops").exists())

    def test_logout_ends_the_session(self):
        user = User.objects.create_user("operator", password="rack-unit-42")
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
        self.client.post(reverse("logout"))
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])


def call_command_safe_seed(testcase):
    """Seed only the demo user + inventory once per test class run."""
    from django.core.management import call_command

    call_command("seed_demo", verbosity=0)


def make_inventory():
    """A compact but complete inventory used by the CRUD tests."""
    site = Site.objects.create(name="Amsterdam AM5", slug="amsterdam-am5", region="eu-west")
    other = Site.objects.create(name="Austin AT1", slug="austin-at1", status="planned")
    rack = Rack.objects.create(site=site, name="AM5-R01", row="Row A", unit_capacity=42)
    small = Rack.objects.create(site=site, name="AM5-R04", row="Row B", unit_capacity=24)
    switch = Device.objects.create(
        rack=rack, name="CORE-SW-01", role=Device.ROLE_SWITCH, manufacturer="Cisco",
        model="Nexus 9336C-FX2", position=10, height=2,
    )
    server = Device.objects.create(
        rack=rack, name="ESX-01", role=Device.ROLE_SERVER, manufacturer="Dell",
        model="PowerEdge R650", position=20, height=1,
    )
    switch_iface = Interface.objects.create(device=switch, name="eth0", type=Interface.TYPE_SFP_PLUS)
    switch_iface2 = Interface.objects.create(device=switch, name="eth1", type=Interface.TYPE_SFP_PLUS)
    server_iface = Interface.objects.create(device=server, name="eno1", type=Interface.TYPE_10GBASE_SR)
    cable = Cable.objects.create(a_interface=switch_iface, b_interface=server_iface)
    Prefix.objects.create(site=site, prefix="10.20.0.0/24", description="Server VLAN")
    return {
        "site": site,
        "other_site": other,
        "rack": rack,
        "small_rack": small,
        "switch": switch,
        "server": server,
        "switch_iface": switch_iface,
        "switch_iface2": switch_iface2,
        "server_iface": server_iface,
        "cable": cable,
    }


class InventoryWalkTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.data = make_inventory()
        cls.user = User.objects.create_user("engineer", password="rack-unit-42")

    def setUp(self):
        self.client.force_login(self.user)

    # --- dashboard --------------------------------------------------------
    def test_dashboard_shows_totals_and_recent_devices(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        totals = response.context["totals"]
        self.assertEqual(totals["sites"], 2)
        self.assertEqual(totals["racks"], 2)
        self.assertEqual(totals["devices"], 2)
        self.assertEqual(totals["cables"], 1)
        self.assertEqual(totals["prefixes"], 1)
        self.assertContains(response, "CORE-SW-01")

    def test_dashboard_site_without_devices_still_lists_zero(self):
        response = self.client.get(reverse("dashboard"))
        rows = {site.slug: site for site in response.context["sites"]}
        self.assertIn("austin-at1", rows)
        self.assertEqual(rows["austin-at1"].device_total, 0)

    # --- sites ------------------------------------------------------------
    def test_create_site_derives_the_slug(self):
        response = self.client.post(
            reverse("site-create"), {"name": "Frankfurt FR2", "status": "active"}
        )
        site = Site.objects.get(name="Frankfurt FR2")
        self.assertEqual(site.slug, "frankfurt-fr2")
        self.assertRedirects(
            response, reverse("site-detail", args=[site.slug]), fetch_redirect_response=False
        )
        self.assertContains(self.client.get(reverse("site-list")), "Frankfurt FR2")

    def test_site_requires_a_name(self):
        response = self.client.post(reverse("site-create"), {"name": "", "status": "active"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A site needs a name.")

    def test_edit_site_updates_the_list_and_detail(self):
        site = self.data["site"]
        response = self.client.post(
            reverse("site-edit", args=[site.slug]),
            {"name": "Amsterdam AM6", "status": "active", "region": "eu-west"},
        )
        self.assertRedirects(
            response, reverse("site-detail", args=[site.slug]), fetch_redirect_response=False
        )
        site.refresh_from_db()
        self.assertEqual(site.name, "Amsterdam AM6")
        self.assertContains(self.client.get(reverse("site-list")), "Amsterdam AM6")

    def test_delete_site_is_refused_while_racks_exist(self):
        site = self.data["site"]
        response = self.client.post(reverse("site-delete", args=[site.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "still has 2 rack")
        self.assertTrue(Site.objects.filter(pk=site.pk).exists())

    def test_delete_site_without_racks_succeeds(self):
        empty = Site.objects.create(name="Empty Hall")
        response = self.client.post(reverse("site-delete", args=[empty.slug]))
        self.assertRedirects(response, reverse("site-list"), fetch_redirect_response=False)
        self.assertFalse(Site.objects.filter(pk=empty.pk).exists())

    # --- racks / elevation -------------------------------------------------
    def test_elevation_renders_every_unit_top_down(self):
        response = self.client.get(reverse("rack-detail", args=[self.data["rack"].pk]))
        rows = response.context["rows"]
        self.assertEqual(len(rows), 42)
        self.assertEqual(rows[0]["unit"], 42)
        self.assertEqual(rows[-1]["unit"], 1)
        occupied = [row["unit"] for row in rows if row["device"]]
        self.assertEqual(occupied, [20, 11, 10])
        self.assertContains(response, 'class="elev-row is-occupied role-switch is-top is-shared"')

    def test_empty_rack_has_42_empty_units_and_a_mount_hint(self):
        response = self.client.get(reverse("rack-detail", args=[self.data["small_rack"].pk]))
        self.assertEqual(len(response.context["rows"]), 24)
        self.assertContains(response, "Every unit is free")
        self.assertContains(response, "?rack=", count=None)

    def test_create_rack_from_a_site_link(self):
        from django.test import Client

        client = Client()
        client.force_login(self.user)
        response = client.post(
            reverse("rack-create") + "?site=amsterdam-am5",
            {"site": self.data["site"].pk, "name": "AM5-R09", "row": "Row C", "unit_capacity": "42"},
        )
        rack = Rack.objects.get(name="AM5-R09")
        self.assertRedirects(
            response, reverse("rack-detail", args=[rack.pk]), fetch_redirect_response=False
        )

    def test_rack_capacity_must_be_at_least_one(self):
        response = self.client.post(
            reverse("rack-create"),
            {"site": self.data["site"].pk, "name": "BAD-R", "row": "", "unit_capacity": "0"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A rack needs at least one rack unit.")
        self.assertFalse(Rack.objects.filter(name="BAD-R").exists())

    def test_delete_rack_is_refused_while_devices_are_mounted(self):
        response = self.client.post(reverse("rack-delete", args=[self.data["rack"].pk]))
        self.assertContains(response, "CORE-SW-01")
        self.assertTrue(Rack.objects.filter(pk=self.data["rack"].pk).exists())

    # --- devices -----------------------------------------------------------
    def test_create_device_places_it_on_the_elevation(self):
        response = self.client.post(
            reverse("device-create"),
            {
                "rack": self.data["rack"].pk, "name": "EDGE-RTR-01", "role": "router",
                "manufacturer": "Juniper", "model": "MX204", "position": "30",
                "height": "2", "face": "front", "status": "active", "serial": "",
            },
        )
        device = Device.objects.get(name="EDGE-RTR-01")
        self.assertRedirects(
            response, reverse("rack-detail", args=[self.data["rack"].pk]),
            fetch_redirect_response=False,
        )
        detail = self.client.get(reverse("device-detail", args=[device.pk]))
        self.assertContains(detail, "U30–U31")
        elevation = self.client.get(reverse("rack-detail", args=[self.data["rack"].pk]))
        shaded = [row["unit"] for row in elevation.context["rows"] if row["device"] == device]
        self.assertEqual(shaded, [31, 30])

    def test_overlapping_device_is_rejected_and_names_the_units(self):
        response = self.client.post(
            reverse("device-create"),
            {
                "rack": self.data["rack"].pk, "name": "CLASH-01", "role": "switch",
                "manufacturer": "", "model": "", "position": "11", "height": "1",
                "face": "front", "status": "active", "serial": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Overlaps")
        self.assertContains(response, "U11")
        self.assertFalse(Device.objects.filter(name="CLASH-01").exists())

    def test_device_that_does_not_fit_is_rejected(self):
        response = self.client.post(
            reverse("device-create"),
            {
                "rack": self.data["rack"].pk, "name": "TOO-TALL", "role": "server",
                "manufacturer": "", "model": "", "position": "41", "height": "4",
                "face": "front", "status": "active", "serial": "",
            },
        )
        self.assertContains(response, "does not fit")
        self.assertFalse(Device.objects.filter(name="TOO-TALL").exists())

    def test_empty_unit_link_prefills_rack_and_position(self):
        rack = self.data["rack"]
        response = self.client.get(f"{reverse('device-create')}?rack={rack.pk}&position=25")
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertEqual(form.initial["rack"], rack.pk)
        self.assertEqual(form.initial["position"], 25)

    def test_edit_device_updates_its_position(self):
        device = self.data["server"]
        response = self.client.post(
            reverse("device-edit", args=[device.pk]),
            {
                "rack": self.data["rack"].pk, "name": "ESX-01", "role": "server",
                "manufacturer": "Dell", "model": "PowerEdge R650", "position": "25",
                "height": "1", "face": "front", "status": "active", "serial": "",
            },
        )
        self.assertRedirects(
            response, reverse("device-detail", args=[device.pk]), fetch_redirect_response=False
        )
        device.refresh_from_db()
        self.assertEqual(device.position, 25)

    def test_device_detail_without_interfaces_invites_the_first_one(self):
        lonely = Device.objects.create(rack=self.data["small_rack"], name="NEW-01", position=1)
        response = self.client.get(reverse("device-detail", args=[lonely.pk]))
        self.assertContains(response, "No interfaces yet")

    # --- interfaces --------------------------------------------------------
    def test_add_interface_from_the_device_page(self):
        device = self.data["server"]
        response = self.client.post(
            reverse("interface-create", args=[device.pk]),
            {"name": "eno2", "type": "10gbase-sr", "mgmt_only": "", "description": "second NIC"},
        )
        self.assertRedirects(
            response, reverse("device-detail", args=[device.pk]), fetch_redirect_response=False
        )
        interface = Interface.objects.get(device=device, name="eno2")
        page = self.client.get(reverse("device-detail", args=[device.pk]))
        self.assertContains(page, "10GBASE-SR")
        self.assertContains(page, "eno2")
        self.assertIsNone(interface.cable)

    def test_interface_name_is_required(self):
        device = self.data["server"]
        response = self.client.post(
            reverse("interface-create", args=[device.pk]),
            {"name": "", "type": "1000base-t"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "An interface needs a name", status_code=400)
        self.assertEqual(Interface.objects.filter(device=device, name="").count(), 0)

    def test_duplicate_interface_name_is_rejected(self):
        device = self.data["server"]
        response = self.client.post(
            reverse("interface-create", args=[device.pk]),
            {"name": "eno1", "type": "10gbase-sr"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "already exists", status_code=400)

    def test_delete_interface_is_refused_while_cabled(self):
        interface = self.data["switch_iface"]
        response = self.client.post(
            reverse("interface-delete", args=[interface.pk]), follow=True
        )
        self.assertContains(response, "still terminates a cable")
        self.assertTrue(Interface.objects.filter(pk=interface.pk).exists())

    def test_delete_interface_without_cable_succeeds(self):
        interface = self.data["switch_iface2"]
        self.client.post(reverse("interface-delete", args=[interface.pk]))
        self.assertFalse(Interface.objects.filter(pk=interface.pk).exists())

    # --- cables ------------------------------------------------------------
    def test_cable_list_shows_both_endpoints(self):
        response = self.client.get(reverse("cable-list"))
        self.assertContains(response, "CORE-SW-01:eth0")
        self.assertContains(response, "ESX-01:eno1")

    def test_create_cable_between_two_free_interfaces(self):
        lonely = Device.objects.create(rack=self.data["rack"], name="SAN-01", position=30)
        lonely_iface = Interface.objects.create(device=lonely, name="ct0.eth0")
        response = self.client.post(
            reverse("cable-create"),
            {
                "a_interface": self.data["switch_iface2"].pk, "b_interface": lonely_iface.pk,
                "type": "fiber-om4", "status": "connected", "label": "ISL", "color": "#3faff3",
            },
        )
        self.assertRedirects(response, reverse("cable-list"), fetch_redirect_response=False)
        cable = Cable.objects.get(b_interface=lonely_iface)
        self.assertEqual(cable.a_interface, self.data["switch_iface2"])

    def test_cable_cannot_use_the_same_interface_twice(self):
        response = self.client.post(
            reverse("cable-create"),
            {
                "a_interface": self.data["switch_iface2"].pk,
                "b_interface": self.data["switch_iface2"].pk,
                "type": "cat6", "status": "connected",
            },
        )
        self.assertContains(response, "two different interfaces")
        self.assertEqual(Cable.objects.count(), 1)

    def test_cable_refused_when_interface_already_has_one(self):
        response = self.client.post(
            reverse("cable-create"),
            {
                "a_interface": self.data["switch_iface"].pk,
                "b_interface": self.data["switch_iface2"].pk,
                "type": "cat6", "status": "connected",
            },
        )
        self.assertContains(response, "already has a cable")
        self.assertEqual(Cable.objects.count(), 1)

    def test_delete_cable_frees_both_interfaces(self):
        cable = self.data["cable"]
        response = self.client.post(reverse("cable-delete", args=[cable.pk]))
        self.assertRedirects(response, reverse("cable-list"), fetch_redirect_response=False)
        self.data["switch_iface"].refresh_from_db()
        self.data["server_iface"].refresh_from_db()
        self.assertIsNone(self.data["switch_iface"].cable)
        self.assertIsNone(self.data["server_iface"].cable)

    def test_delete_device_removes_its_cables(self):
        device = self.data["switch"]
        response = self.client.post(reverse("device-delete", args=[device.pk]))
        self.assertRedirects(
            response, reverse("rack-detail", args=[self.data["rack"].pk]),
            fetch_redirect_response=False,
        )
        self.assertEqual(Cable.objects.count(), 0)

    # --- prefixes ----------------------------------------------------------
    def test_add_prefix_appears_on_list_and_site_page(self):
        response = self.client.post(
            reverse("prefix-create"),
            {"site": self.data["site"].pk, "prefix": "10.40.0.0/25", "status": "active",
             "description": "Edge LAN"},
        )
        self.assertRedirects(response, reverse("prefix-list"), fetch_redirect_response=False)
        self.assertContains(self.client.get(reverse("prefix-list")), "10.40.0.0/25")
        self.assertContains(
            self.client.get(reverse("site-detail", args=[self.data["site"].slug])),
            "10.40.0.0/25",
        )

    def test_invalid_cidr_is_rejected(self):
        response = self.client.post(
            reverse("prefix-create"),
            {"site": self.data["site"].pk, "prefix": "10.20.0.0/33", "status": "active"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "valid CIDR")
        self.assertEqual(Prefix.objects.count(), 1)

    def test_site_filter_narrows_the_prefix_list(self):
        Prefix.objects.create(site=self.data["other_site"], prefix="10.50.0.0/24")
        filtered = self.client.get(reverse("prefix-list"), {"site": "amsterdam-am5"})
        self.assertContains(filtered, "10.20.0.0/24")
        self.assertNotContains(filtered, "10.50.0.0/24")
        everything = self.client.get(reverse("prefix-list"))
        self.assertContains(everything, "10.50.0.0/24")

    # --- navigation between distinct screens -------------------------------
    def test_the_four_primary_screens_are_distinct(self):
        bodies = {}
        for name, args in [
            ("dashboard", []),
            ("site-list", []),
            ("rack-detail", [self.data["rack"].pk]),
            ("device-detail", [self.data["switch"].pk]),
        ]:
            response = self.client.get(reverse(name, args=args))
            self.assertEqual(response.status_code, 200)
            bodies[name] = response.content
        self.assertEqual(len(set(bodies.values())), len(bodies))


class SeededAppTests(TestCase):
    """The demo dataset must make every screen real on a cold boot."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command

        call_command("seed_demo", verbosity=0)

    def test_seed_creates_the_demo_user_with_the_documented_password(self):
        self.assertTrue(User.objects.filter(username="cenius", email=DEMO_EMAIL).exists())
        login = self.client.post(
            reverse("login"), {"username": "cenius", "password": DEMO_PASSWORD}
        )
        self.assertRedirects(login, reverse("dashboard"), fetch_redirect_response=False)

    def test_seed_is_idempotent(self):
        from django.core.management import call_command

        before = (
            Site.objects.count(), Rack.objects.count(), Device.objects.count(),
            Interface.objects.count(), Cable.objects.count(), Prefix.objects.count(),
        )
        call_command("seed_demo", verbosity=0)
        after = (
            Site.objects.count(), Rack.objects.count(), Device.objects.count(),
            Interface.objects.count(), Cable.objects.count(), Prefix.objects.count(),
        )
        self.assertEqual(before, after)
        self.assertGreaterEqual(after[0], 3)
        self.assertGreaterEqual(after[2], 24)
        self.assertGreaterEqual(after[4], 12)

    def test_every_seeded_rack_renders_its_elevation(self):
        self.client.force_login(User.objects.get(username="cenius"))
        for rack in Rack.objects.all():
            response = self.client.get(reverse("rack-detail", args=[rack.pk]))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(response.context["rows"]), rack.unit_capacity)

    def test_dashboard_totals_match_the_seed(self):
        self.client.force_login(User.objects.get(username="cenius"))
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.context["totals"]["sites"], Site.objects.count())
        self.assertContains(response, "Amsterdam AM5")
        self.assertContains(response, "Frankfurt FR2")


class EmptyInventoryTests(TestCase):
    """An empty database must render friendly empty states, never a 500."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("fresh", password="rack-unit-42")

    def setUp(self):
        self.client.force_login(self.user)

    def test_dashboard_invites_the_first_site(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nothing inventoried yet")
        self.assertContains(response, reverse("site-create"))

    def test_every_list_renders_its_empty_state(self):
        for name, text in [
            ("site-list", "No sites yet"),
            ("rack-list", "No racks yet"),
            ("device-list", "No devices match this filter"),
            ("cable-list", "No cables yet"),
            ("prefix-list", "No prefixes for this filter"),
        ]:
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)
            self.assertContains(response, text)

    def test_health_endpoint_answers_ok(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")
