# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    troc_lot_id = fields.Many2one('stock.lot', string='Equipment Serial')
    troc_helpdesk_ticket_id = fields.Many2one('helpdesk.ticket', string='RMA Ticket')
    troc_picking_kind = fields.Selection(
        selection=[
            ('deploy', 'Deploy'),
            ('return', 'Return'),
            ('repair_in', 'Receive at Repair'),
            ('redeploy', 'Redeploy'),
        ],
    )

    def _action_done(self):
        res = super()._action_done()
        self._troc_apply_equipment_state_from_picking()
        return res

    def _troc_get_field_ops_locations(self, picking):
        Profile = self.env['troc.field.ops.profile']
        program = False
        if picking.troc_helpdesk_ticket_id:
            program = picking.troc_helpdesk_ticket_id.troc_program_id
        elif picking.troc_lot_id and picking.troc_lot_id.troc_program_id:
            program = picking.troc_lot_id.troc_program_id
        if not program:
            return {}
        profile = Profile._troc_resolve_field_ops(program=program)
        warehouse = profile.warehouse_id
        return {
            'repair': warehouse.troc_repair_location_id,
            'transit': warehouse.troc_transit_location_id,
            'warehouse_stock': warehouse.lot_stock_id,
        }

    def _troc_apply_equipment_state_from_picking(self):
        Store = self.env['troc.store']
        for picking in self.filtered('troc_lot_id'):
            lot = picking.troc_lot_id
            dest = picking.location_dest_id
            store = Store.search([('stock_location_id', '=', dest.id)], limit=1)
            locations = self._troc_get_field_ops_locations(picking)
            repair_loc = locations.get('repair')
            transit_loc = locations.get('transit')
            warehouse_stock = locations.get('warehouse_stock')

            if store:
                lot.write({
                    'troc_current_store_id': store.id,
                    'troc_equipment_state': 'in_store',
                })
            elif repair_loc and dest == repair_loc:
                lot.write({
                    'troc_current_store_id': False,
                    'troc_equipment_state': 'in_repair',
                })
            elif transit_loc and dest == transit_loc:
                lot.write({'troc_equipment_state': 'in_transit'})
            elif warehouse_stock and dest == warehouse_stock:
                lot.write({
                    'troc_current_store_id': False,
                    'troc_equipment_state': 'in_warehouse',
                })

            if picking.troc_picking_kind == 'redeploy' and store:
                lot.troc_equipment_state = 'in_store'

            if picking.troc_helpdesk_ticket_id:
                ticket = picking.troc_helpdesk_ticket_id
                if picking.troc_picking_kind == 'return' and ticket.troc_rma_stage == 'approved':
                    ticket.troc_rma_stage = 'in_transit'
                elif picking.troc_picking_kind == 'repair_in' and ticket.troc_rma_stage in ('in_transit', 'approved'):
                    ticket.troc_rma_stage = 'received'

    @api.model
    def _troc_get_internal_picking_type(self, lot, location_src, location_dest):
        """Resolve internal transfer type from the warehouse tied to move locations."""
        warehouse = (
            location_src.warehouse_id
            or location_dest.warehouse_id
            or self.env['stock.warehouse'].search([
                ('company_id', '=', lot.company_id.id),
            ], limit=1)
        )
        if not warehouse:
            raise UserError(_(
                'No warehouse found for company "%(company)s". '
                'Configure Inventory before deploying equipment.',
                company=lot.company_id.display_name,
            ))
        picking_type = warehouse.int_type_id
        if not picking_type:
            picking_type = self.env['stock.picking.type'].with_context(
                active_test=False,
            ).search([
                ('code', '=', 'internal'),
                ('warehouse_id', '=', warehouse.id),
            ], limit=1)
        if not picking_type:
            raise UserError(_(
                'Warehouse "%(warehouse)s" has no internal transfer operation type.',
                warehouse=warehouse.display_name,
            ))
        return picking_type

    @api.model
    def _troc_create_serial_picking(
        self,
        lot,
        location_src,
        location_dest,
        picking_kind,
        ticket=None,
    ):
        """Create, confirm and assign an internal picking for one serialized unit."""
        picking_type = self._troc_get_internal_picking_type(
            lot, location_src, location_dest,
        )

        picking = self.create({
            'picking_type_id': picking_type.id,
            'location_id': location_src.id,
            'location_dest_id': location_dest.id,
            'origin': ticket.name if ticket else lot.name,
            'troc_lot_id': lot.id,
            'troc_helpdesk_ticket_id': ticket.id if ticket else False,
            'troc_picking_kind': picking_kind,
            'move_ids': [(0, 0, {
                'name': lot.product_id.display_name,
                'product_id': lot.product_id.id,
                'product_uom_qty': 1.0,
                'product_uom': lot.product_uom_id.id,
                'location_id': location_src.id,
                'location_dest_id': location_dest.id,
            })],
        })
        picking.action_confirm()
        move = picking.move_ids[0]
        self.env['stock.move.line'].create({
            'move_id': move.id,
            'product_id': lot.product_id.id,
            'product_uom_id': lot.product_uom_id.id,
            'qty_done': 1.0,
            'lot_id': lot.id,
            'location_id': location_src.id,
            'location_dest_id': location_dest.id,
            'picking_id': picking.id,
        })
        picking.button_validate()
        return picking
