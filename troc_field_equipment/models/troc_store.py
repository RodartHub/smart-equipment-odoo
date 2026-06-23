# -*- coding: utf-8 -*-

import logging
from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class TrocStore(models.Model):
    _name = 'troc.store'
    _description = 'T-ROC Retail Store'
    _order = 'store_number, name'

    name = fields.Char(required=True)
    store_number = fields.Char(required=True, index=True)
    program_id = fields.Many2one(
        'troc.retail.program',
        required=True,
        ondelete='restrict',
    )
    retailer = fields.Char(related='program_id.retailer', store=True, readonly=True)
    partner_id = fields.Many2one('res.partner')
    stock_location_id = fields.Many2one(
        'stock.location',
        readonly=True,
        copy=False,
    )
    ambassador_user_ids = fields.Many2many(
        'res.users',
        'troc_store_ambassador_rel',
        'store_id',
        'user_id',
        string='Ambassadors',
    )
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        related='program_id.company_id',
        store=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        stores = super().create(vals_list)
        stores._troc_provision_locations()
        stores._troc_sync_ambassador_users()
        return stores

    def write(self, vals):
        old_ambassadors = {}
        if 'ambassador_user_ids' in vals:
            for store in self:
                old_ambassadors[store.id] = store.ambassador_user_ids.ids
        res = super().write(vals)
        if 'ambassador_user_ids' in vals:
            self._troc_sync_ambassador_users(old_ambassadors)
        return res

    def _troc_provision_locations(self):
        Profile = self.env['troc.field.ops.profile']
        for store in self:
            if store.stock_location_id:
                continue
            try:
                profile = Profile._troc_resolve_field_ops(store=store)
            except Exception as e:
                _logger.error(
                    'Error resolving field ops profile for store %s: %s',
                    store.name,
                    e,
                )
                continue
            stores_root = profile.warehouse_id.troc_stores_parent_location_id
            if not stores_root:
                continue
            location = self.env['stock.location'].create({
                'name': f"Store #{store.store_number}",
                'location_id': stores_root.id,
                'usage': 'internal',
                'company_id': store.company_id.id,
            })
            store.stock_location_id = location.id

    def _troc_sync_ambassador_users(self, old_ambassadors=None):
        old_ambassadors = old_ambassadors or {}
        for store in self:
            for user in store.ambassador_user_ids:
                if not user.troc_active_store_id:
                    user.troc_active_store_id = store.id
            removed_ids = set(old_ambassadors.get(store.id, [])) - set(store.ambassador_user_ids.ids)
            for user in self.env['res.users'].browse(removed_ids):
                if user.troc_active_store_id == store:
                    remaining = user.troc_store_ids
                    user.troc_active_store_id = remaining[:1].id if remaining else False

    @api.model
    def portal_get_redeploy_targets(self, program_id):
        """Return active stores in the same program for redeploy selection."""
        stores = self.search([
            ('program_id', '=', program_id),
            ('active', '=', True),
        ])
        return [{
            'id': s.id,
            'name': s.name,
            'store_number': s.store_number,
            'display_name': f"{s.retailer} #{s.store_number} — {s.name}",
        } for s in stores]

    @api.model
    def _load_demo_inventory(self):
        """Create quants for demo serials (called from demo data)."""
        if not self.env.ref('troc_field_equipment.product_kiosk_x1', raise_if_not_found=False):
            return
        program = self.env.ref('troc_field_equipment.program_tcl_walmart', raise_if_not_found=False)
        if not program or not program.field_ops_profile_id:
            return
        profile = self.env['troc.field.ops.profile']._troc_resolve_field_ops(program=program)
        Lot = self.env['stock.lot']
        Quant = self.env['stock.quant']
        warehouse_stock = profile.warehouse_id.lot_stock_id
        repair_loc = profile.warehouse_id.troc_repair_location_id
        layout = {
            'SN-TCL-001': 'store_474',
            'SN-TCL-002': 'store_474',
            'SN-TCL-003': None,
            'SN-TCL-004': 'store_1201',
            'SN-TCL-005': '__repair__',
        }
        for lot_name, store_xmlid in layout.items():
            lot = Lot.search([('name', '=', lot_name)], limit=1)
            if not lot:
                continue
            lot.write({'troc_program_id': program.id})
            if store_xmlid == '__repair__':
                location = repair_loc
                lot.troc_equipment_state = 'in_repair'
            elif store_xmlid:
                store = self.env.ref(f'troc_field_equipment.{store_xmlid}')
                location = store.stock_location_id
                lot.write({
                    'troc_current_store_id': store.id,
                    'troc_equipment_state': 'in_store',
                })
            else:
                location = warehouse_stock
                lot.troc_equipment_state = 'in_warehouse'
            Quant._update_available_quantity(
                lot.product_id, location, 1.0, lot_id=lot,
            )
