# Rackmap Data Center Inventory — complete Django admin panel example app

This repository contains the complete source for **Rackmap Data Center Inventory**, an open-source admin panel built with Django. Rackmap is a Django, server-rendered data-center inventory app: sign in, then model sites that own racks, racks that render a unit-by-unit elevation (U42 down to U1) with devices shaded in place, devices carrying role…. Everything Rackmap Data Center Inventory needs to run is here — code, seed data, install scripts. Apache-2.0-licensed — use Rackmap Data Center Inventory commercially, self-host it, or [remix Rackmap Data Center Inventory on cenius.ai](https://cenius.ai/marketplace/p/rackmap-data-center-inventory?ref=gh&utm_campaign=rackmap-data-center-inventory-django) to make it yours.


[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE) ![Stack](https://img.shields.io/badge/Stack-Django-3b82f6) [![Built with cenius.ai](https://img.shields.io/badge/Built%20with-cenius.ai-8b5cf6)](https://cenius.ai)

[![Open in cenius.ai](https://img.shields.io/badge/▶%20Open%20%26%20edit%20in-cenius.ai-8b5cf6?style=for-the-badge)](https://cenius.ai/marketplace/p/rackmap-data-center-inventory?ref=gh&utm_campaign=rackmap-data-center-inventory-django)

> **▶ [Open & edit in cenius.ai](https://cenius.ai/marketplace/p/rackmap-data-center-inventory?ref=gh&utm_campaign=rackmap-data-center-inventory-django)** — one click to an editable workspace: describe changes in plain English, get an instant preview, one-click deploy and host. Modifications made on the platform come with full rebrand & relicense rights.

_Local clone? See [Quick start](#quick-start) below. cenius.ai is the zero-setup path._

## Demo

![Rackmap Data Center Inventory — admin panel](.github/media/poster.png)

![Rackmap Data Center Inventory demo — admin panel built with Django](.github/media/hero_flagship.gif)

▶ **[Full demo walkthrough](https://cenius.ai/marketplace/p/rackmap-data-center-inventory?ref=gh&utm_campaign=rackmap-data-center-inventory-django)** — watch it on the project page · [download MP4](.github/media/demo.mp4)

## Screenshots

<img src=".github/media/shot-1.png" width="32%" alt="Rackmap Data Center Inventory admin panel screenshot 1"/> <img src=".github/media/shot-2.png" width="32%" alt="Rackmap Data Center Inventory admin panel screenshot 2"/> <img src=".github/media/shot-3.png" width="32%" alt="Rackmap Data Center Inventory admin panel screenshot 3"/>

## Architecture

Django project, delivered as a complete runnable codebase (81 files). Top-level layout: `inventory/`, `rackmap/`, `static/`, `templates/`. The setup script (`install.sh`) installs runtime dependencies and loads a starter dataset so the app is immediately usable. Full setup details: [`INSTALL.md`](INSTALL.md).

## Features

- Account sign-up, login and logout
- Inventory dashboard
- Sites CRUD
- Racks with unit-by-unit elevation view
- Devices with role, model and rack position
- Device interfaces
- Cables connecting device interfaces
- IP prefixes assigned per site
- One-command demo seed data
- README and open-source packaging

## Quick start

```bash
./install.sh   # installs dependencies + seeds demo data
```

See [`INSTALL.md`](INSTALL.md) for full setup and usage instructions.

## Usage guide

A short walkthrough of what the app actually does. Start it with
`python3 manage.py runserver 0.0.0.0:8000` and sign in as
**cenius@cenius.ai / cenius**.

### 1. Dashboard — what is in the inventory

`/` shows totals for sites, racks, devices, interfaces, cables and prefixes, a
per-site table (with rack and device counts, each row linking into the site), the
eight most recently added devices, a role breakdown and the latest cables. Every
number comes from the database, so it changes the moment you edit something.

### 2. Sites

- `/sites/` lists every site with its status, region and counts.
- `+ New site` at `/sites/new/` needs only a name; the slug shown in the form is
  derived from it (`Amsterdam AM5` → `amsterdam-am5`) and stays stable after
  creation.
- A site detail page (`/sites/amsterdam-am5/`) shows its record, its racks with
  occupancy meters, and its IP prefixes.
- Deleting a site is refused while racks still belong to it — the confirmation
  page names how many must be moved or deleted first.

### 3. Racks and the elevation

_Full guide: [`USAGE.md`](USAGE.md)_

## FAQ

### How do I get Rackmap Data Center Inventory running locally?

Grab the repo and run `./install.sh` — it handles packages and seed data in one go. After that, [`INSTALL.md`](INSTALL.md) walks you through starting the server. No external accounts required.

### Can non-developers customise Rackmap Data Center Inventory?

Describe what you want changed on [cenius.ai](https://cenius.ai/marketplace/p/rackmap-data-center-inventory?ref=gh&utm_campaign=rackmap-data-center-inventory-django) — no code editing needed; the platform produces a fresh build you can download and deploy.

### Can I use Rackmap Data Center Inventory in a commercial project?

The code is under the Apache-2.0 license, which allows commercial use without restriction. You can build, sell, and deploy it freely. Full text: [LICENSE](LICENSE).

### Can I rebrand or white-label Rackmap Data Center Inventory?

Absolutely. [Open it on cenius.ai](https://cenius.ai/marketplace/p/rackmap-data-center-inventory?ref=gh&utm_campaign=rackmap-data-center-inventory-django) and remix it there — platform modifications come with full rebrand and relicense rights over your derivative, so the result is entirely yours.

### Which framework or language does Rackmap Data Center Inventory use?

Django. The full source in this repository is exactly what the app runs. Highlights include racks with unit-by-unit elevation view.

## License & rebranding

Released under the [Apache License 2.0](LICENSE) (© 2026 Cenius AI) — free for personal and commercial use. The Cenius name/logo are trademarks (see NOTICE).

**Need a customized version?** [Remix this app on cenius.ai](https://cenius.ai/marketplace/p/rackmap-data-center-inventory?ref=gh&utm_campaign=rackmap-data-center-inventory-django) — modifications made on the platform come with **full rebrand & relicense rights** over your derivative.

## Built with cenius.ai

This entire application — code, design, seeded demo data — was generated on **[cenius.ai](https://cenius.ai)** from a plain-English description.

- 🚀 [Build your own app on cenius.ai](https://cenius.ai)
- 🎛️ [Remix Rackmap Data Center Inventory on the marketplace](https://cenius.ai/marketplace/p/rackmap-data-center-inventory?ref=gh&utm_campaign=rackmap-data-center-inventory-django) — open it in a workspace, prompt for changes, and ship your own version.

More open-source apps: [the Cenius-ai catalog](https://github.com/Cenius-ai) · [showcase index](https://github.com/Cenius-ai/showcase)
