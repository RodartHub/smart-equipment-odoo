# Smart Equipment Theme

Odoo 18 theme module for the T-ROC field equipment portal. Provides AppShell OWL, design tokens (light/dark), EN/ES language selector, and multisite isolation via `website.theme_id`.

Visual reference: Stitch project **Smart Equipment Field Portal** (manual token translation to SCSS).

## Prerequisites

- Odoo 18 with **Website**, **Portal**, **Helpdesk** (Enterprise)
- `troc_field_equipment` installed (ORM API `portal_*`)

## Install

```bash
cd /home/rodrigo/Documentos/proyectos/smart_retail
./odoo/odoo-bin -c odoo_conf/odoo.conf -d YOUR_DB \
  -i theme_smart_equipment,troc_field_equipment --without-demo=false
```

Assign the theme: **Website → Configuration → Website → Themes → Smart Equipment Theme**.

Or use demo data which creates website `Smart Equipment` with theme pre-assigned.

## Multisite (local dev)

Add to `/etc/hosts`:

```
127.0.0.1 smart.equipment.localhost
```

Optional nginx server block pointing `smart.equipment.localhost` to Odoo (port 8069).

| Website | Domain | Theme |
|---------|--------|-------|
| Main | `localhost` | Default (no T-ROC routes) |
| Smart Equipment | `smart.equipment.localhost` | `theme_smart_equipment` |

T-ROC routes (`/my/troc/*`) redirect to `/my` when the active website does not have this theme.

## Portal URLs

- App entry: `/my/troc/app`
- Legacy routes (set initial tab): `/my/troc/equipment`, `/my/troc/support`
- Deep links: `?tab=rmas`, `?rma=42`, `?equipment=7`
- PWA manifest: `/my/troc/manifest.webmanifest`

Post-login redirect:

```
/web/login?redirect=/my/troc/app
```

## Navigation (portal v2)

| Role | Tabs |
|------|------|
| Ambassador | Home, Equipment, RMAs |
| Support | Home, Queue, My Cases, History |

- **Store switcher** in header when an ambassador has multiple stores (calls `portal_set_active_store`)
- **Support queue:** unassigned tickets with **Available** badge and **Claim** button
- **My Cases:** tickets assigned to the current technician (**My Case** badge)
- Workflow actions hidden on tickets assigned to other technicians
- **Mobile:** bottom navigation bar (`< 768px`)
- **Desktop:** horizontal tabs under header
- **User menu:** logout, language, dark mode, password & security
- **Global search** in header (serials and RMAs)
- **Detail views** for equipment and RMA tickets with activity timeline

## Demo users

| User | Login | Password |
|------|-------|----------|
| Ambassador 474 | ambassador474@demo.troc | demo |
| Ambassador 1201 | ambassador1201@demo.troc | demo |
| Support | support@demo.troc | demo |

Use the Smart Equipment website domain for the themed experience.

## Dark mode

Toggle from the user menu in the header. Preference stored in cookie `color_scheme` (`light` / `dark`) and applied via `data-bs-theme` on `<html>`.

## Languages

Website must have EN + ES enabled. AppShell header selector switches language via localized URLs.

Load Spanish translations:

```bash
./odoo/odoo-bin -c odoo_conf/odoo.conf -d YOUR_DB \
  --stop-after-init -u theme_smart_equipment --load-language=es_ES
```

## Tests

```bash
./odoo/odoo-bin -c odoo_conf/odoo.conf -d smart_retail_db \
  --test-enable --stop-after-init \
  -u troc_field_equipment,theme_smart_equipment \
  --test-tags /troc_field_equipment,/theme_smart_equipment
```

## 12-minute interview script

1. **Backend (2 min)** — T-ROC Field Ops → Programs → *TCL Mobile @ Walmart*.
2. **Deploy (2 min)** — Deploy **SN-TCL-003** to Store **474**.
3. **Ambassador (3 min)** — Login as `ambassador474@demo.troc` → Home KPIs → Equipment tab → open serial detail → Report Issue on **SN-TCL-001** → RMAs tab with badge.
4. **Support (4 min)** — Login `support@demo.troc` → Queue (try Kanban) → open RMA → Approve → … → Close; History tab for closed tickets.
5. **Traceability (1 min)** — Backend serial RMA smart button.

Toggle EN/ES and light/dark from user menu. Test mobile bottom nav in devtools.
