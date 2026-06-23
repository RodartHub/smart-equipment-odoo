# -*- coding: utf-8 -*-

from odoo.tests import tagged
from odoo.tests.common import HttpCase


@tagged('post_install', '-at_install')
class TestThemePortalNav(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ambassador = cls.env.ref('troc_field_equipment.user_ambassador474')
        cls.support = cls.env.ref('troc_field_equipment.user_support')
        cls.website_smart = cls.env.ref(
            'theme_smart_equipment.website_smart_equipment',
            raise_if_not_found=False,
        )

    def _open_smart_app(self, user, path='/my/troc/app'):
        if not self.website_smart:
            self.skipTest('Smart Equipment demo website not loaded')
        self.website_smart.theme_id = self.env.ref('base.module_theme_smart_equipment')
        self.authenticate(user.login, 'demo')
        return self.url_open(
            path,
            allow_redirects=True,
            headers={'Host': self.website_smart.domain or 'localhost'},
        )

    def test_app_shell_loads_for_ambassador(self):
        response = self._open_smart_app(self.ambassador)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'theme_smart_equipment.app_shell', response.content)
        self.assertIn(b'theme_smart_equipment.portal_nav', response.content)
        self.assertIn(b'theme_smart_equipment.user_menu', response.content)

    def test_legacy_equipment_route(self):
        response = self._open_smart_app(self.ambassador, '/my/troc/equipment')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'"initialTab": "equipment"', response.content)

    def test_legacy_support_route(self):
        response = self._open_smart_app(self.support, '/my/troc/support')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'"initialTab": "queue"', response.content)

    def test_support_app_includes_my_cases_tab(self):
        response = self._open_smart_app(self.support)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'my_cases', response.content)

    def test_manifest_route(self):
        if not self.website_smart:
            self.skipTest('Smart Equipment demo website not loaded')
        self.website_smart.theme_id = self.env.ref('base.module_theme_smart_equipment')
        response = self.url_open(
            '/my/troc/manifest.webmanifest',
            headers={'Host': self.website_smart.domain or 'localhost'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Smart Equipment', response.content)
