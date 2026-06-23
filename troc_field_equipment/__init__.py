# -*- coding: utf-8 -*-

from . import models
from . import wizard
from . import controllers


def normalize_support_users(env):
    """Shared helper for pre_init and pre-migrate."""
    group_support = env.ref('troc_field_equipment.group_troc_support', raise_if_not_found=False)
    if not group_support:
        return
    refs = (
        'base.group_user',
        'helpdesk.group_helpdesk_user',
        'stock.group_stock_user',
        'troc_field_equipment.group_troc_user',
    )
    remove_ids = []
    for xmlid in refs:
        group = env.ref(xmlid, raise_if_not_found=False)
        if group:
            remove_ids.append(group.id)
    portal = env.ref('base.group_portal')
    candidates = group_support.users
    demo_support = env.ref('troc_field_equipment.user_support', raise_if_not_found=False)
    if demo_support:
        candidates |= demo_support
    for user in candidates:
        target_groups = [portal.id, group_support.id]
        current = set(user.groups_id.ids)
        if current == set(target_groups) and user.share:
            continue
        user.sudo().write({
            'share': True,
            'groups_id': [(6, 0, target_groups)],
        })


def pre_init_hook(env):
    """Normalize support users to portal-only on fresh install."""
    normalize_support_users(env)


def _migrate_troc_store_id(env):
    """Copy legacy troc_store_id column to M2M + active store."""
    env.cr.execute("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = 'res_users' AND column_name = 'troc_store_id'
    """)
    if env.cr.fetchone():
        env.cr.execute("""
            SELECT id, troc_store_id
            FROM res_users
            WHERE troc_store_id IS NOT NULL
        """)
        Store = env['troc.store']
        for user_id, store_id in env.cr.fetchall():
            user = env['res.users'].browse(user_id)
            store = Store.browse(store_id)
            if not store.exists():
                continue
            store.ambassador_user_ids = [(4, user.id)]
            if not user.troc_active_store_id:
                user.troc_active_store_id = store.id

    group_ambassador = env.ref('troc_field_equipment.group_troc_ambassador', raise_if_not_found=False)
    if group_ambassador:
        for user in group_ambassador.users:
            if user.troc_store_ids and not user.troc_active_store_id:
                user.troc_active_store_id = user.troc_store_ids[0].id


def _ensure_demo_field_ops_profile(env):
    """Create/link demo field ops profile and re-provision bootstrap stores."""
    program = env.ref('troc_field_equipment.program_tcl_walmart', raise_if_not_found=False)
    if not program:
        return env['troc.field.ops.profile']
    company = program.company_id
    Profile = env['troc.field.ops.profile']
    profile = Profile.search([
        ('company_id', '=', company.id),
        ('name', '=', 'T-ROC Demo'),
    ], limit=1)
    if not profile:
        profile = Profile.create({
            'name': 'T-ROC Demo',
            'company_id': company.id,
        })
    if program.field_ops_profile_id != profile:
        program.field_ops_profile_id = profile.id
    Quant = env['stock.quant']
    new_parent = profile.warehouse_id.troc_stores_parent_location_id
    for store in program.store_ids:
        if store.stock_location_id and store.stock_location_id.location_id == new_parent:
            continue
        old_loc = store.stock_location_id
        old_quants = Quant.search([('location_id', '=', old_loc.id)]) if old_loc else Quant.browse()
        store.stock_location_id = False
        store._troc_provision_locations()
        if old_quants and store.stock_location_id:
            old_quants.write({'location_id': store.stock_location_id.id})
        if old_loc and old_loc.exists():
            # Keep legacy locations: done stock moves still reference them.
            old_loc.sudo().write({'active': False})
    env['troc.store']._load_demo_inventory()
    return profile


def post_init_hook(env):
    """Set demo user passwords, migrate legacy store assignments, normalize support."""
    normalize_support_users(env)
    _migrate_troc_store_id(env)
    _ensure_demo_field_ops_profile(env)
    passwords = {
        'troc_field_equipment.user_ambassador474': 'demo',
        'troc_field_equipment.user_ambassador1201': 'demo',
        'troc_field_equipment.user_support': 'demo',
    }
    for xmlid, password in passwords.items():
        user = env.ref(xmlid, raise_if_not_found=False)
        if user:
            user.password = password
