# -*- coding: utf-8 -*-

import os

from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError


@tagged('post_install', '-at_install')
class TestTrocPortalContext(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from odoo.addons.troc_field_equipment import (
            normalize_support_users,
            _migrate_troc_store_id,
            _ensure_demo_field_ops_profile,
        )
        normalize_support_users(cls.env)
        _migrate_troc_store_id(cls.env)
        _ensure_demo_field_ops_profile(cls.env)
        cls.amb474 = cls.env.ref('troc_field_equipment.user_ambassador474')
        cls.amb1201 = cls.env.ref('troc_field_equipment.user_ambassador1201')
        cls.support = cls.env.ref('troc_field_equipment.user_support')
        cls.store474 = cls.env.ref('troc_field_equipment.store_474')
        cls.store1201 = cls.env.ref('troc_field_equipment.store_1201')
        cls.store474.ambassador_user_ids = [(4, cls.amb474.id)]
        cls.store1201.ambassador_user_ids = [(4, cls.amb1201.id)]
        if not cls.amb474.troc_active_store_id:
            cls.amb474.troc_active_store_id = cls.store474.id
        if not cls.amb1201.troc_active_store_id:
            cls.amb1201.troc_active_store_id = cls.store1201.id
        cls.env['troc.store']._load_demo_inventory()
        cls.portal_user = cls.env['res.users'].create({
            'name': 'Plain Portal',
            'login': 'plain_portal@demo.troc',
            'groups_id': [(6, 0, [cls.env.ref('base.group_portal').id])],
        })

    def test_ambassador_context_by_group(self):
        ctx = self.env['res.users'].with_user(self.amb474).portal_get_user_context()
        self.assertEqual(ctx['role'], 'ambassador')
        self.assertIn('stores', ctx)
        self.assertIn('active_store', ctx)
        self.assertEqual(ctx['active_store']['number'], '474')
        self.assertEqual(ctx['store']['number'], '474')

    def test_support_context_by_group(self):
        ctx = self.env['res.users'].with_user(self.support).portal_get_user_context()
        self.assertEqual(ctx['role'], 'support')
        self.assertNotIn('store', ctx)
        self.assertTrue(self.support.share)

    def test_no_role_without_group(self):
        user = self.portal_user.copy({'login': 'store_only@demo.troc'})
        self.store474.ambassador_user_ids = [(4, user.id)]
        user.troc_active_store_id = self.store474.id
        ctx = self.env['res.users'].with_user(user).portal_get_user_context()
        self.assertEqual(ctx['role'], 'none')

    def test_roles_mutually_exclusive(self):
        with self.assertRaises(ValidationError):
            self.portal_user.write({
                'troc_role_ambassador': True,
                'troc_role_support': True,
            })

    def test_multi_store_context_and_switch(self):
        self.store1201.ambassador_user_ids = [(4, self.amb474.id)]
        ctx = self.env['res.users'].with_user(self.amb474).portal_get_user_context()
        self.assertEqual(len(ctx['stores']), 2)
        new_ctx = self.env['res.users'].with_user(self.amb474).portal_set_active_store(
            self.store1201.id
        )
        self.assertEqual(new_ctx['active_store']['number'], '1201')
        eq = self.env['stock.lot'].with_user(self.amb474).portal_get_my_equipment()
        names = {e['name'] for e in eq}
        self.assertIn('SN-TCL-004', names)
        self.assertNotIn('SN-TCL-001', names)
        # Switch back: record rules must follow the new active store without stale cache.
        self.env['res.users'].with_user(self.amb474).portal_set_active_store(
            self.store474.id
        )
        eq_back = self.env['stock.lot'].with_user(self.amb474).portal_get_my_equipment()
        back_names = {e['name'] for e in eq_back}
        self.assertIn('SN-TCL-001', back_names)
        self.assertNotIn('SN-TCL-004', back_names)

    def test_bootstrap_has_no_demo_users(self):
        bootstrap = os.path.join(
            os.path.dirname(__file__), '..', 'data', 'troc_bootstrap.xml',
        )
        with open(bootstrap, encoding='utf-8') as handle:
            content = handle.read()
        self.assertNotIn('model="res.users"', content)
        self.assertNotIn('demo_rma_ticket', content)
