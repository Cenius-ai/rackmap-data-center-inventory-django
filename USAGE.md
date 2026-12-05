# Using Rackmap

A short walkthrough of what the app actually does. Start it with
`python3 manage.py runserver 0.0.0.0:8000` and sign in as
**cenius@cenius.ai / cenius**.

## 1. Dashboard — what is in the inventory

`/` shows totals for sites, racks, devices, interfaces, cables and prefixes, a
per-site table (with rack and device counts, each row linking into the site), the
eight most recently added devices, a role breakdown and the latest cables. Every
number comes from the database, so it changes the moment you edit something.

## 2. Sites

- `/sites/` lists every site with its status, region and counts.
- `+ New site` at `/sites/new/` needs only a name; the slug shown in the form is
  derived from it (`Amsterdam AM5` → `amsterdam-am5`) and stays stable after
  creation.
- A site detail page (`/sites/amsterdam-am5/`) shows its record, its racks with
  occupancy meters, and its IP prefixes.
- Deleting a site is refused while racks still belong to it — the confirmation
  page names how many must be moved or deleted first.

## 3. Racks and the elevation

- `+ New rack` (from a site page the site is preselected) stores a name, row and
  unit capacity (42 by default, minimum 1).
- Opening a rack (`/racks/1/`) renders the elevation: one row per unit from the
  highest unit down to U1. Occupied units are shaded by device role and labelled
  with the device name; the first row of a multi-unit device also shows its role,
  height and full range.
- Clicking a device opens it. Clicking an empty unit opens the device form with
  that rack and starting unit already filled in — `+ mount at U12` is a real link.
- Deleting a rack is refused while devices are mounted, and the page lists them.

## 4. Devices

- `/devices/` lists devices with role, rack, position, model and interface count;
  the rail filters by role.
- The device form captures name, role, manufacturer, model, rack, starting unit,
  height, face, status and serial. Units are counted from the floor: U1 is the
  lowest. A device at U10 with height 2 occupies U10–U11.
- Two rules are enforced server-side and shown next to the position field:
  - a range that overlaps another device is refused with the conflicting units
    named (`Overlaps CORE-SW-01 (U10–U11)… Conflicting units: U11`);
  - a range that extends past the rack capacity is refused
    (`U41–U44 does not fit: AM5-R01 is 42U tall…`).
- The device detail page shows its interface table, the cables terminating on
  those interfaces, and an inline "Add an interface" form.

## 5. Interfaces and cables

- Interfaces have a name, a type (1000BASE-T, SFP+, 10GBASE-SR, …), a
  management-only flag and a description. Names are unique per device.
- Deleting an interface that still terminates a cable is refused; the message
  names the cable to remove first.
- `Connect cable` (`/cables/new/`) picks an A-side and a B-side interface. Both
  selects are grouped by device. A cable between the same interface twice, or onto
  an interface that already has a cable end, is refused with an explanation.
- `/cables/` shows both endpoint devices and interface names plus type, status,
  label and colour swatch. Deleting a cable leaves both interfaces unconnected
  again, which you can see on either device page.

## 6. IP prefixes

- `/prefixes/` lists CIDR blocks with their IP version, site, status and
  description; the rail filters the list by site.
- `+ Add prefix` validates with Python's `ipaddress`: `10.20.0.0/33` is rejected
  with an inline message, and `10.20.0.5/24` is normalised to `10.20.0.0/24`.
- Prefixes also appear on their site's detail page, and deleting one is a
  confirmed action.

## Keyboard and accessibility

- Every interactive control is a real link, button or form control, reachable by
  `Tab`, with a visible focus ring.
- `/` focuses the row filter in the rail; `Enter` submits the focused form.
- Form errors appear next to their field, and typed values are preserved on a
  failed submit.
- Submit buttons disable themselves on submit so a double-click cannot create two
  records.
- Tables reflow into stacked label/value cards on narrow screens; the elevation
  keeps one row per unit at every width.

## Demo commands

```bash
python3 manage.py seed_demo            # idempotent
python3 manage.py seed_demo --flush    # clear inventory, then seed
pytest -q                              # 59 tests (or: python3 manage.py test inventory)
```
