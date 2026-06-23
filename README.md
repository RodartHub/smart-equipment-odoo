# Smart Equipment — Odoo 18 Field Ops Portal

Odoo addons for retail field operations: serialized equipment lifecycle (kiosks, displays), RMA workflow via Helpdesk, and a modern portal for store ambassadors and support technicians.

Built for **T-ROC** scenarios (retail programs, stores, dedicated field-ops warehouse).

## Modules

| Module | Type | Responsibility |
|--------|------|----------------|
| [`troc_field_equipment`](troc_field_equipment/) | Application | Models, inventory, helpdesk, security, and ORM `portal_*` API |
| [`theme_smart_equipment`](theme_smart_equipment/) | Website theme | OWL portal (AppShell), HTTP routes, login, light/dark UI, i18n |

```
┌─────────────────────────────────────────────────────────────────┐
│                     Portal (browser)                            │
│   Ambassador: equipment, report issues, store-scoped RMAs         │
│   Support: queue, assigned cases, repair/redeploy workflow      │
└────────────────────────────┬────────────────────────────────────┘
                             │ JSON-RPC  portal_* methods
┌────────────────────────────▼────────────────────────────────────┐
│              theme_smart_equipment                              │
│   /my/troc/*  ·  AppShell OWL  ·  auth & redirects              │
└────────────────────────────┬────────────────────────────────────┘
                             │ depends
┌────────────────────────────▼────────────────────────────────────┐
│              troc_field_equipment                               │
│   Programs · Stores · Serials · Pickings · Helpdesk RMA         │
└─────────────────────────────────────────────────────────────────┘
```

Per-module documentation:

- [troc_field_equipment/README.md](troc_field_equipment/README.md) — backend, field ops profiles, user onboarding
- [theme_smart_equipment/README.md](theme_smart_equipment/README.md) — multisite, portal navigation, PWA, demo script

---

## What it does

### Backend (`troc_field_equipment`)

- **Retail programs** (`troc.retail.program`): brand, retailer, linked stores.
- **Stores** (`troc.store`): store number, stock location, assigned ambassadors.
- **Serialized equipment** (extended `stock.lot`): state (`in_store`, `in_repair`, `ready`, …), current store, program.
- **Field ops profile** (`troc.field.ops.profile`): dedicated T-ROC warehouse (not the default ERP warehouse), transit and repair locations, helpdesk team with `auto_assignment=False`.
- **RMA / Helpdesk** (`helpdesk.ticket`): tickets linked to serial and store, workflow stages, return/receive/redeploy pickings.
- **Portal API** (`portal_get_*`, `portal_action_*`): consumed by the OWL frontend; optional REST stub only.

### Frontend (`theme_smart_equipment`)

- Responsive **AppShell** with role-based tabs.
- **Ambassador**: Home (KPIs), Equipment, RMAs; active store switcher for multi-store users.
- **Support**: Home (queue metrics), Queue, My Cases, History; claim and workflow actions on ticket detail.
- Login and redirects tailored to the Smart Equipment website.
- Light/dark mode, EN/ES selector, global search, PWA manifest.

---

## Requirements

- **Odoo 18**
- Enterprise: **Helpdesk**
- Community: **Stock**, **Website**, **Portal**, **Mail**, **Web**
- Python 3.10+ and PostgreSQL (standard Odoo stack)

> Helpdesk is Enterprise. Other dependencies are typical for Website + Inventory setups.

---

## Installation

1. Clone this repository (or copy `custom_addons`) into your Odoo `addons_path`.

2. Install both modules:

```bash
./odoo-bin -c odoo.conf -d YOUR_DATABASE \
  -i troc_field_equipment,theme_smart_equipment
```

With demo data (test users and equipment):

```bash
./odoo-bin -c odoo.conf -d YOUR_DATABASE \
  -i troc_field_equipment,theme_smart_equipment --without-demo=false
```

3. Assign the theme to the target website: **Website → Configuration → Website → Themes → Smart Equipment Theme**.

4. Configure one **Field Ops Profile** per company before production use (see the backend module README).

---

## Production setup

1. **Field Ops Profile** — T-ROC Field Ops → Configuration → Field Ops Profiles. One per company; provisions warehouse, locations, and helpdesk team.
2. **Retail program** — Link stores to the field ops profile.
3. **Portal users** — Settings → Users → **T-ROC Field Ops** tab:
   - **Field Ambassador**: assign stores and default active store.
   - **Support Technician**: portal group + T-ROC support only (no internal Helpdesk user).
4. Roles are **mutually exclusive**.

---

## Portal roles and URLs

| Role | Odoo group | Post-login destination |
|------|------------|------------------------|
| Ambassador | `group_troc_ambassador` | `/my/troc/app` |
| Support technician | `group_troc_support` | `/my/troc/support` |
| No T-ROC role | — | `/my` (standard portal) |

Main routes (only on websites with `theme_smart_equipment`):

| Route | Description |
|-------|-------------|
| `/my/troc/app` | AppShell entry |
| `/my/troc/equipment` | Equipment tab (ambassador) |
| `/my/troc/support` | Queue tab (support) |
| `/web/login?redirect=/my/troc/app` | Portal login |

Deep links: `?tab=rmas`, `?rma=42`, `?equipment=7`

---

## Local development (multisite)

To isolate the portal from the main website:

```bash
# /etc/hosts
127.0.0.1 smart.equipment.localhost
```

Point a reverse proxy (Apache or Nginx) to Odoo on port 8069. Example configs may live in the parent project under `odoo_conf/`.

| Website | Typical domain | Theme |
|---------|----------------|-------|
| Main | `localhost` | Default (no T-ROC routes) |
| Smart Equipment | `smart.equipment.localhost` | `theme_smart_equipment` |

`/my/troc/*` routes redirect to `/my` when the active website does **not** have this theme.

---

## Demo users

Only when installed with `--without-demo=false`:

| User | Login | Password | Role |
|------|-------|----------|------|
| Ambassador Store 474 | `ambassador474@demo.troc` | `demo` | Ambassador |
| Ambassador Store 1201 | `ambassador1201@demo.troc` | `demo` | Ambassador |
| T-ROC Support | `support@demo.troc` | `demo` | Support |

Use the `smart.equipment.localhost` domain for the themed experience.

---

## RMA workflow (summary)

```
Ambassador reports issue on serial
        ↓
Unassigned RMA ticket → Support queue
        ↓
Technician claims → Approve → Return → Received → Repair
        ↓
Mark Ready → Redeploy to store → Closed
```

Stock moves (return, transit, repair, redeploy) are created as internal pickings linked to the ticket.

---

## Tests

```bash
./odoo-bin -c odoo.conf -d YOUR_DATABASE \
  --test-enable --stop-after-init \
  -u troc_field_equipment,theme_smart_equipment \
  --test-tags /troc_field_equipment,/theme_smart_equipment
```

---

## Repository layout

```
custom_addons/
├── README.md                    ← this file
├── troc_field_equipment/        # Backend field ops + portal API
│   ├── models/
│   ├── security/
│   ├── views/
│   ├── tests/
│   └── README.md
└── theme_smart_equipment/       # Theme + OWL portal
    ├── controllers/
    ├── static/src/components/
    ├── views/
    ├── tests/
    └── README.md
```

---

## License

LGPL-3 — see module headers and `__manifest__.py` files.

---

## Author

Smart Retail
