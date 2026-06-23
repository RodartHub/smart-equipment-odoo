# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError

from .troc_i18n_mixin import troc_selection_label


class StockLot(models.Model):
    _inherit = 'stock.lot'

    troc_program_id = fields.Many2one('troc.retail.program', string='Retail Program')
    troc_current_store_id = fields.Many2one('troc.store', string='Current Store')
    troc_equipment_state = fields.Selection(
        selection=[
            ('in_warehouse', 'In Warehouse'),
            ('in_store', 'In Store'),
            ('in_transit', 'In Transit'),
            ('in_repair', 'In Repair'),
            ('ready', 'Ready for Redeploy'),
            ('decommissioned', 'Decommissioned'),
        ],
        default='in_warehouse',
        string='Equipment State',
        tracking=True,
    )
    troc_ticket_ids = fields.One2many(
        'helpdesk.ticket',
        'troc_lot_id',
        string='RMA Tickets',
    )
    troc_ticket_count = fields.Integer(compute='_compute_troc_ticket_count')
    troc_picking_count = fields.Integer(compute='_compute_troc_picking_count')

    @api.depends('troc_ticket_ids')
    def _compute_troc_ticket_count(self):
        for lot in self:
            lot.troc_ticket_count = len(lot.troc_ticket_ids)

    def _compute_troc_picking_count(self):
        Picking = self.env['stock.picking']
        for lot in self:
            lot.troc_picking_count = Picking.search_count([
                ('troc_lot_id', '=', lot.id),
            ])

    def action_view_troc_tickets(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('RMA Tickets'),
            'res_model': 'helpdesk.ticket',
            'view_mode': 'list,form,kanban',
            'domain': [('troc_lot_id', '=', self.id)],
        }

    def action_view_troc_pickings(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Transfers'),
            'res_model': 'stock.picking',
            'view_mode': 'list,form',
            'domain': [('troc_lot_id', '=', self.id)],
        }

    def _troc_serialize_portal(self):
        self.ensure_one()
        open_rma = self.troc_ticket_ids.filtered(
            lambda t: t.troc_is_rma and t.troc_rma_stage not in ('closed',)
        )[:1]
        return {
            'id': self.id,
            'name': self.name,
            'state': self.troc_equipment_state,
            'state_label': troc_selection_label(
                self, 'troc_equipment_state', self.troc_equipment_state,
            ),
            'store': {
                'id': self.troc_current_store_id.id,
                'name': self.troc_current_store_id.name,
                'store_number': self.troc_current_store_id.store_number,
            } if self.troc_current_store_id else None,
            'program': self.troc_program_id.name if self.troc_program_id else None,
            'open_rma': {
                'id': open_rma.id,
                'name': open_rma.name,
                'stage': open_rma.troc_rma_stage,
                'stage_label': troc_selection_label(
                    open_rma, 'troc_rma_stage', open_rma.troc_rma_stage,
                ),
            } if open_rma else None,
        }

    @api.model
    def portal_get_my_equipment(self):
        user = self.env.user
        active_store = user._troc_portal_active_store()
        if not active_store:
            return []
        lots = self.search([
            ('troc_current_store_id', '=', active_store.id),
        ])
        return [lot._troc_serialize_portal() for lot in lots]

    def _troc_check_portal_access(self):
        self.ensure_one()
        user = self.env.user
        if user.has_group('troc_field_equipment.group_troc_ambassador'):
            active_store = user._troc_portal_active_store()
            at_store = active_store and self.troc_current_store_id == active_store
            has_store_ticket = self.troc_ticket_ids.filtered(
                lambda t: t.troc_is_rma and active_store and t.troc_store_id == active_store
            )
            if not at_store and not has_store_ticket:
                raise UserError(_('Access denied.'))

    def portal_get_equipment_detail(self):
        self.ensure_one()
        self._troc_check_portal_access()
        data = self._troc_serialize_portal()
        data['tickets'] = [{
            'id': t.id,
            'name': t.name,
            'stage': t.troc_rma_stage,
            'stage_label': troc_selection_label(t, 'troc_rma_stage', t.troc_rma_stage),
            'failure_type': t.troc_failure_type,
            'failure_type_label': troc_selection_label(
                t, 'troc_failure_type', t.troc_failure_type,
            ),
        } for t in self.troc_ticket_ids.sorted('create_date', reverse=True)]
        return data
