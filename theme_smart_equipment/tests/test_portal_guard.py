# -*- coding: utf-8 -*-

from odoo.tests import tagged
from odoo.tests.common import HttpCase


@tagged('post_install', '-at_install')
class TestThemePortalGuard(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ambassador = cls.env.ref('troc_field_equipment.user_ambassador474')
        cls.website_main = cls.env.ref('website.default_website')
        cls.website_smart = cls.env.ref('theme_smart_equipment.website_smart_equipment', raise_if_not_found=False)

    def test_route_blocked_without_theme(self):
        """T-ROC routes redirect on main website without Smart Equipment theme."""
        self.authenticate(self.ambassador.login, 'demo')
        response = self.url_open('/my/troc/app', allow_redirects=False)
        self.assertIn(response.status_code, (301, 302, 303))
        location = response.headers.get('Location', '')
        self.assertTrue(
            location.endswith('/my') or '/my' in location,
            f'Expected redirect to /my, got {location}',
        )

    def test_route_allowed_with_theme(self):
        if not self.website_smart:
            self.skipTest('Smart Equipment demo website not loaded')
        self.website_smart.theme_id = self.env.ref('base.module_theme_smart_equipment')
        self.authenticate(self.ambassador.login, 'demo')
        response = self.url_open(
            '/my/troc/app',
            allow_redirects=True,
            headers={'Host': self.website_smart.domain or 'localhost'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'theme_smart_equipment.app_shell', response.content)
