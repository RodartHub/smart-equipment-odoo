# -*- coding: utf-8 -*-

from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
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
    for user in group_support.users:
        commands = [(3, gid) for gid in remove_ids if gid in user.groups_id.ids]
        if portal.id not in user.groups_id.ids:
            commands.append((4, portal.id))
        if commands:
            user.write({'groups_id': commands})
