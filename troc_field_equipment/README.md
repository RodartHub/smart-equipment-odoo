# T-ROC Field Equipment

Odoo 18 module for T-ROC retail field operations: serialized kiosk lifecycle, RMA helpdesk workflow, and ORM API for portal apps.

**Portal UI** (OWL, SCSS, routes) lives in `theme_smart_equipment`. This module provides business logic only.

## Prerequisites

- Odoo 18 with **Helpdesk** (Enterprise), **Stock**, **Portal**, **Website**
- `custom_addons` on your `addons_path` (already configured in `smart_retail`)
- For portal UI: install `theme_smart_equipment` and assign it to the target website

## Install

**Production (no demo users):**

```bash
./odoo/odoo-bin -c odoo_conf/odoo.conf -d YOUR_DB -i troc_field_equipment,theme_smart_equipment
```

**With demo data:**

```bash
./odoo/odoo-bin -c odoo_conf/odoo.conf -d YOUR_DB -i troc_field_equipment,theme_smart_equipment --without-demo=false
```

## Field ops profile (required before operating)

Each company needs exactly one **Field Ops Profile** (`troc.field.ops.profile`) before activating retail programs or running RMA/deploy flows.

1. Go to **T-ROC Field Ops → Configuration → Field Ops Profiles** and create a profile for the company.
2. The system provisions a **dedicated T-ROC warehouse** (`troc_is_field_ops=True`) with Stores, Returns Transit, and Repair Center locations, plus a helpdesk team with `auto_assignment=False`.
3. Link retail programs to that profile (defaulted automatically when only one profile exists for the company).

The Odoo default warehouse created with the company is **not** used for field ops. It remains for general ERP inventory.

Demo/bootstrap installs create a **T-ROC Demo** profile automatically via `post_init_hook` or migration `18.0.1.2.0`.

## User onboarding (production)

Demo users are **not** created on a clean install. Create portal users from **Settings → Users**:

1. Open the **T-ROC Field Ops** tab on the user form.
2. **Field Ambassador** — toggle on, assign one or more stores (`troc_store_ids`), set default **Active store**.
3. **Support Technician** — toggle on (portal user with `group_troc_support` only; no internal Helpdesk user group).

Roles are mutually exclusive. Role detection in the portal uses Odoo groups, not legacy flags.

## Multi-store ambassadors

- Source of truth: `troc.store.ambassador_user_ids` (synced to `res.users.troc_store_ids`).
- Portal scope uses **active store** (`troc_active_store_id`); ambassadors switch stores in the AppShell header.
- Record rules and `portal_*` methods filter equipment and RMAs by active store.

## Support queue and assignment

- Helpdesk team T-ROC has `auto_assignment=False`.
- New RMAs from the portal are created with `user_id` empty.
- **Queue** tab: unassigned open tickets (`user_id=False`).
- **My Cases** tab: tickets assigned to the logged-in technician.
- **Claim** button or auto-claim on first workflow action; other technicians cannot view or act on assigned tickets.

## Demo users (demo data only)

| User | Login | Password | Role |
|------|-------|----------|------|
| Ambassador (Store 474) | ambassador474@demo.troc | demo | Portal ambassador |
| Ambassador (Store 1201) | ambassador1201@demo.troc | demo | Portal ambassador |
| Support | support@demo.troc | demo | Portal support |

## Portal URLs (theme required)

- App: `/my/troc/app`
- Legacy: `/my/troc/equipment`, `/my/troc/support`

Login: `/web/login?redirect=/my/troc/app`

See `theme_smart_equipment/README.md` for multisite setup.

## Tests

```bash
./odoo/odoo-bin -c odoo_conf/odoo.conf -d smart_retail_db \
  --test-enable --stop-after-init -u troc_field_equipment,theme_smart_equipment \
  --test-tags /troc_field_equipment,/theme_smart_equipment
```

## Optional REST stub

```
GET /api/troc/v1/equipment/SN-TCL-001
```

Requires authenticated session (`auth=user`).
