# -*- coding: utf-8 -*-

import json

from odoo import http
from odoo.http import request


class TrocApi(http.Controller):

    @http.route('/api/troc/v1/equipment/<string:serial>', type='http', auth='user', methods=['GET'], csrf=False)
    def equipment_by_serial(self, serial, **kw):
        """Optional REST stub delegating to ORM portal read."""
        lot = request.env['stock.lot'].search([('name', '=', serial)], limit=1)
        if not lot:
            return request.make_response(
                json.dumps({'error': 'not_found'}),
                headers=[('Content-Type', 'application/json')],
                status=404,
            )
        data = lot.portal_get_equipment_detail()
        return request.make_response(
            json.dumps(data),
            headers=[('Content-Type', 'application/json')],
        )
