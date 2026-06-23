# -*- coding: utf-8 -*-

import logging

import odoo.exceptions
import odoo.modules.registry
import werkzeug.exceptions
from markupsafe import Markup

from odoo import http, tools, _
from odoo.addons.auth_signup.controllers.main import AuthSignupHome
from odoo.addons.auth_signup.models.res_users import SignupError
from odoo.addons.web.controllers.home import CREDENTIAL_PARAMS, SIGN_UP_REQUEST_PARAMS, ensure_db
from odoo.addons.website.controllers.main import Website as WebsiteMain
from odoo.http import request

_logger = logging.getLogger(__name__)


class ThemeSmartEquipmentAuth(WebsiteMain, AuthSignupHome):

    def _is_smart_equipment_website(self):
        from .website import _is_smart_equipment_website
        return _is_smart_equipment_website()

    def _login_redirect(self, uid, redirect=None):
        if self._is_smart_equipment_website():
            from .website import _troc_portal_landing_url
            user = request.env['res.users'].sudo().browse(uid)
            landing = _troc_portal_landing_url(user)
            if landing:
                redirect = landing
        return super()._login_redirect(uid, redirect=redirect)

    @http.route(website=True, auth='public', sitemap=False)
    def web_login(self, redirect=None, **kw):
        if not self._is_smart_equipment_website():
            return super().web_login(redirect=redirect, **kw)

        ensure_db()
        request.params['login_success'] = False
        if request.httprequest.method == 'GET' and redirect and request.session.uid:
            return request.redirect(redirect)

        if request.env.uid is None:
            if request.session.uid is None:
                request.env['ir.http']._auth_method_public()
            else:
                request.update_env(user=request.session.uid)

        values = {k: v for k, v in request.params.items() if k in SIGN_UP_REQUEST_PARAMS}
        values.update(self.get_auth_signup_config())
        values.setdefault('redirect', redirect or '/my/troc/app')
        values['signup_enabled'] = False

        try:
            values['databases'] = http.db_list()
        except odoo.exceptions.AccessDenied:
            values['databases'] = None

        if request.httprequest.method == 'POST':
            try:
                credential = {
                    key: value for key, value in request.params.items()
                    if key in CREDENTIAL_PARAMS and value
                }
                credential.setdefault('type', 'password')
                auth_info = request.session.authenticate(request.db, credential)
                request.params['login_success'] = True
                return request.redirect(self._login_redirect(auth_info['uid'], redirect=values.get('redirect')))
            except odoo.exceptions.AccessDenied as e:
                if e.args == odoo.exceptions.AccessDenied().args:
                    values['error'] = _('Wrong login/password')
                else:
                    values['error'] = e.args[0]
        elif request.params.get('error') == 'access':
            values['error'] = _(
                'Only employees can access this database. Please contact the administrator.'
            )

        if 'login' not in values and request.session.get('auth_login'):
            values['login'] = request.session.get('auth_login')

        if not tools.config['list_db']:
            values['disable_database_manager'] = True

        response = request.render('theme_smart_equipment.tse_login', values)
        response.headers['Cache-Control'] = 'no-cache'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['Content-Security-Policy'] = "frame-ancestors 'self'"
        return response

    @http.route('/web/login_successful', type='http', auth='user', website=True, sitemap=False)
    def login_successful_external_user(self, **kwargs):
        if self._is_smart_equipment_website():
            from .website import _troc_portal_landing_url
            landing = _troc_portal_landing_url(request.env.user)
            return request.redirect(landing or '/my')
        return super().login_successful_external_user(**kwargs)

    @http.route('/web/signup', type='http', auth='public', website=True, sitemap=False)
    def web_auth_signup(self, *args, **kw):
        if self._is_smart_equipment_website():
            return request.redirect('/web/login?redirect=/my/troc/app')
        return super().web_auth_signup(*args, **kw)

    @http.route('/web/reset_password', type='http', auth='public', website=True, sitemap=False)
    def web_auth_reset_password(self, *args, **kw):
        if not self._is_smart_equipment_website():
            return super().web_auth_reset_password(*args, **kw)

        qcontext = self.get_auth_signup_qcontext()
        qcontext.setdefault('redirect', '/my/troc/app')

        if not qcontext.get('token') and not qcontext.get('reset_password_enabled'):
            raise werkzeug.exceptions.NotFound()

        if 'error' not in qcontext and request.httprequest.method == 'POST':
            try:
                if not request.env['ir.http']._verify_request_recaptcha_token('password_reset'):
                    raise odoo.exceptions.UserError(
                        _('Suspicious activity detected by Google reCaptcha.')
                    )
                if qcontext.get('token'):
                    self.do_signup(qcontext)
                    return self.web_login(*args, **kw)
                login = qcontext.get('login')
                if not login:
                    raise odoo.exceptions.UserError(_('No login provided.'))
                _logger.info(
                    'Password reset attempt for <%s> by user <%s> from %s',
                    login, request.env.user.login, request.httprequest.remote_addr,
                )
                request.env['res.users'].sudo().reset_password(login)
                qcontext['message'] = _('Password reset instructions sent to your email')
            except odoo.exceptions.UserError as e:
                qcontext['error'] = e.args[0]
            except SignupError:
                qcontext['error'] = _('Could not reset your password')
                _logger.exception('error when resetting password')
            except Exception as e:
                qcontext['error'] = str(e)

        response = request.render('theme_smart_equipment.tse_reset_password', qcontext)
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['Content-Security-Policy'] = "frame-ancestors 'self'"
        return response
