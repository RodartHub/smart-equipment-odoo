# -*- coding: utf-8 -*-

import html
import json
import re

from odoo.tests import tagged
from odoo.tests.common import HttpCase, TransactionCase


@tagged('post_install', '-at_install')
class TestPortalAppPropsContract(TransactionCase):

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
        cls.ambassador = cls.env.ref('troc_field_equipment.user_ambassador474')
        cls.store474 = cls.env.ref('troc_field_equipment.store_474')
        cls.store1201 = cls.env.ref('troc_field_equipment.store_1201')

    def test_portal_props_include_multi_stores(self):
        """SSR props must mirror portal_get_user_context stores list."""
        self.store474.ambassador_user_ids = [(4, self.ambassador.id)]
        self.store1201.ambassador_user_ids = [(4, self.ambassador.id)]
        ctx = self.env['res.users'].with_user(self.ambassador).portal_get_user_context()
        props = {
            'initialRole': ctx.get('role'),
            'initialStore': ctx.get('store'),
            'initialStores': ctx.get('stores', []),
        }
        self.assertEqual(props['initialRole'], 'ambassador')
        self.assertEqual(len(props['initialStores']), 2)
        numbers = {s['number'] for s in props['initialStores']}
        self.assertEqual(numbers, {'474', '1201'})


@tagged('post_install', '-at_install')
class TestPortalAppProps(HttpCase):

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
        cls.ambassador = cls.env.ref('troc_field_equipment.user_ambassador474')
        cls.store474 = cls.env.ref('troc_field_equipment.store_474')
        cls.store1201 = cls.env.ref('troc_field_equipment.store_1201')
        cls.website_smart = cls.env.ref(
            'theme_smart_equipment.website_smart_equipment',
            raise_if_not_found=False,
        )

    def _extract_app_props(self, content):
        match = re.search(
            rb'name="theme_smart_equipment\.app_shell"[^>]*props="([^"]+)"',
            content,
        )
        self.assertTrue(match, 'AppShell owl-component props not found in response')
        return json.loads(html.unescape(match.group(1).decode()))

    def test_ssr_props_include_multi_stores(self):
        if not self.website_smart:
            self.skipTest('Smart Equipment demo website not loaded')
        self.store474.ambassador_user_ids = [(4, self.ambassador.id)]
        self.store1201.ambassador_user_ids = [(4, self.ambassador.id)]
        if not self.ambassador.troc_active_store_id:
            self.ambassador.troc_active_store_id = self.store474.id
        self.website_smart.theme_id = self.env.ref('base.module_theme_smart_equipment')
        self.authenticate(self.ambassador.login, 'demo')
        response = self.url_open(
            '/my/troc/app',
            allow_redirects=True,
            headers={'Host': self.website_smart.domain or 'localhost'},
        )
        self.assertEqual(response.status_code, 200)
        props = self._extract_app_props(response.content)
        self.assertEqual(props.get('initialRole'), 'ambassador')
        stores = props.get('initialStores', [])
        self.assertEqual(len(stores), 2)
        numbers = {s['number'] for s in stores}
        self.assertEqual(numbers, {'474', '1201'})
