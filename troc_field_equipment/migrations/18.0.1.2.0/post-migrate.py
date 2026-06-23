# -*- coding: utf-8 -*-

from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    from odoo.addons.troc_field_equipment import _ensure_demo_field_ops_profile
    _ensure_demo_field_ops_profile(env)
