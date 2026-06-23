# -*- coding: utf-8 -*-

import json

from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal
from .website import _troc_portal_landing_url


class ThemeSmartEquipmentPortal(CustomerPortal):

    def _is_smart_equipment_website(self):
        # theme_id is ir.module.module — portal users cannot read it without sudo
        theme = request.website.sudo().theme_id
        return bool(theme) and theme.name == 'theme_smart_equipment'

    def _guard_website(self):
        if not self._is_smart_equipment_website():
            return request.redirect('/my')
        return None

    def _get_user_context(self):
        return request.env['res.users'].portal_get_user_context()

    def _get_language_options(self):
        """Return [lang_code, url_code, label, return_url] for the language selector."""
        options = []
        for lg in request.website.language_ids:
            return_url = request.env['ir.http']._url_localized(
                lang_code=lg.code,
                prefetch_langs=True,
                force_default_lang=True,
            )
            options.append([
                lg.code,
                lg.url_code,
                lg.name.split('/')[-1].strip(),
                return_url,
            ])
        return options

    @http.route()
    def home(self, **kw):
        if self._is_smart_equipment_website():
            landing = _troc_portal_landing_url(request.env.user)
            if landing:
                return request.redirect(landing)
        return super().home(**kw)

    def _render_app_shell(self, initial_tab=None, **extra):
        ctx = self._get_user_context()
        if ctx.get('role') == 'none':
            return request.redirect('/my')
        values = {
            'page_name': 'troc_app',
            'troc_role': ctx.get('role'),
            'troc_store': ctx.get('store'),
            'troc_user_name': ctx.get('user_name'),
            'troc_lang': ctx.get('lang'),
            'troc_languages': self._get_language_options(),
            'troc_app_props': json.dumps({
                'languages': self._get_language_options(),
                'currentLang': request.lang.code,
                'initialRole': ctx.get('role'),
                'initialStore': ctx.get('store'),
                'initialStores': ctx.get('stores', []),
                'initialTab': initial_tab,
            }),
        }
        values.update(extra)
        return request.render('theme_smart_equipment.portal_app_page', values)

    @http.route('/my/troc/app', type='http', auth='user', website=True)
    def portal_app(self, **kw):
        redirect = self._guard_website()
        if redirect:
            return redirect
        return self._render_app_shell()

    @http.route('/my/troc/equipment', type='http', auth='user', website=True)
    def portal_equipment(self, **kw):
        redirect = self._guard_website()
        if redirect:
            return redirect
        return self._render_app_shell(initial_tab='equipment')

    @http.route('/my/troc/support', type='http', auth='user', website=True)
    def portal_support(self, **kw):
        redirect = self._guard_website()
        if redirect:
            return redirect
        return self._render_app_shell(initial_tab='queue')

    @http.route('/my/troc/manifest.webmanifest', type='http', auth='public', website=True)
    def portal_manifest(self, **kw):
        redirect = self._guard_website()
        if redirect:
            return redirect
        manifest = {
            'name': 'Smart Equipment',
            'short_name': 'SmartEquip',
            'start_url': '/my/troc/app',
            'display': 'standalone',
            'background_color': '#f8fafc',
            'theme_color': '#0d9488',
            'icons': [
                {
                    'src': '/theme_smart_equipment/static/description/theme_smart_equipment.svg',
                    'sizes': 'any',
                    'type': 'image/svg+xml',
                },
            ],
        }
        return request.make_response(
            json.dumps(manifest),
            headers=[('Content-Type', 'application/manifest+json')],
        )

    @http.route('/my/troc/sw.js', type='http', auth='public', website=True)
    def portal_service_worker(self, **kw):
        redirect = self._guard_website()
        if redirect:
            return redirect
        body = (
            "self.addEventListener('install', (e) => { self.skipWaiting(); });\n"
            "self.addEventListener('activate', (e) => { self.clients.claim(); });\n"
        )
        return request.make_response(body, headers=[('Content-Type', 'application/javascript')])
