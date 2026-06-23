# -*- coding: utf-8 -*-

from odoo import fields, models, _
from odoo.exceptions import UserError


class TrocDeployWizard(models.TransientModel):
    _name = 'troc.deploy.wizard'
    _description = 'Deploy Equipment to Store'

    lot_id = fields.Many2one(
        'stock.lot',
        string='Serial Number',
        required=True,
        domain="[('troc_program_id', '!=', False)]",
    )
    store_id = fields.Many2one(
        'troc.store',
        string='Target Store',
        required=True,
        domain="[('program_id.state', '=', 'active')]",
    )
    program_id = fields.Many2one(
        related='store_id.program_id',
        readonly=True,
    )

    def action_deploy(self):
        self.ensure_one()
        lot = self.lot_id
        store = self.store_id
        if store.program_id.state == 'closed':
            raise UserError(_('Cannot deploy to a closed program.'))
        if not store.stock_location_id:
            raise UserError(_('Store has no stock location configured.'))
        profile = self.env['troc.field.ops.profile']._troc_resolve_field_ops(program=store.program_id)
        warehouse_stock = profile.warehouse_id.lot_stock_id
        picking = self.env['stock.picking']._troc_create_serial_picking(
            lot,
            warehouse_stock,
            store.stock_location_id,
            'deploy',
        )
        lot.write({
            'troc_current_store_id': store.id,
            'troc_program_id': store.program_id.id,
        })
        return {
            'type': 'ir.actions.act_window',
            'name': _('Deploy Transfer'),
            'res_model': 'stock.picking',
            'view_mode': 'form',
            'res_id': picking.id,
        }
