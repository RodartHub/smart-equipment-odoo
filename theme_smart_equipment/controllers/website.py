# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request
from odoo.addons.website.controllers.main import Website, WebsiteSession


def _is_smart_equipment_website():
    website = getattr(request, 'website', None)
    if not website:
        return False
    theme = website.sudo().theme_id
    return bool(theme) and theme.name == 'theme_smart_equipment'


def _troc_portal_landing_url(user):
    """Portal entry URL for T-ROC roles on the Smart Equipment website."""
    if user.has_group('troc_field_equipment.group_troc_support'):
        return '/my/troc/support'
    if user.has_group('troc_field_equipment.group_troc_ambassador'):
        return '/my/troc/app'
    if user.has_group('troc_field_equipment.group_troc_manager'):
        return '/my/troc/app'
    return None


class ThemeSmartEquipmentWebsite(Website):

    @http.route('/', auth='public', website=True, sitemap=True)
    def index(self, **kw):
        if _is_smart_equipment_website():
            if request.session.uid:
                user = request.env['res.users'].sudo().browse(request.session.uid)
                if not user._is_public():
                    landing = _troc_portal_landing_url(user)
                    return request.redirect(landing or '/my')
            return request.redirect('/web/login?redirect=/my/troc/app')
        return super().index(**kw)


class ThemeSmartEquipmentWebsiteSession(WebsiteSession):

    @http.route(auth='public')
    def logout(self, redirect='/odoo', **kw):
        if _is_smart_equipment_website():
            redirect = kw.get('redirect') or '/web/login?redirect=/my/troc/app'
        return super().logout(redirect=redirect, **kw)
