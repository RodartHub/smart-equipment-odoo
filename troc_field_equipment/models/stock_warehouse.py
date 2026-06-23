# -*- coding: utf-8 -*-

from odoo import fields, models, _


class StockWarehouse(models.Model):
    _inherit = 'stock.warehouse'

    troc_is_field_ops = fields.Boolean(
        string='T-ROC Field Ops',
        default=False,
    )
    troc_stores_parent_location_id = fields.Many2one(
        'stock.location',
        string='Stores Parent',
        readonly=True,
    )
    troc_transit_location_id = fields.Many2one(
        'stock.location',
        string='Returns Transit',
        readonly=True,
    )
    troc_repair_location_id = fields.Many2one(
        'stock.location',
        string='Repair Center',
        readonly=True,
    )

    def _get_locations_values(self, vals, code=False):
        sub_locations = super()._get_locations_values(vals, code=code)
        if vals.get('troc_is_field_ops'):
            company_id = vals.get(
                'company_id',
                self.default_get(['company_id'])['company_id'],
            )
            code = (vals.get('code') or code or '').replace(' ', '').upper()
            sub_locations.update({
                'troc_stores_parent_location_id': {
                    'name': _('Stores'),
                    'active': True,
                    'usage': 'view',
                    'barcode': self._valid_barcode(code + 'STORES', company_id),
                },
                'troc_transit_location_id': {
                    'name': _('Returns Transit'),
                    'active': True,
                    'usage': 'internal',
                    'barcode': self._valid_barcode(code + 'TRANSIT', company_id),
                },
                'troc_repair_location_id': {
                    'name': _('Repair Center'),
                    'active': True,
                    'usage': 'internal',
                    'barcode': self._valid_barcode(code + 'REPAIR', company_id),
                },
            })
        return sub_locations
