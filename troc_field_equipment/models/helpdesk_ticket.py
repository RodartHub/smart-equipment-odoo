# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools.mail import html_to_inner_content

from .troc_i18n_mixin import troc_selection_label

TROC_RMA_STAGES = [
    ('new', 'New'),
    ('approved', 'Approved'),
    ('in_transit', 'In Transit'),
    ('received', 'Received'),
    ('under_repair', 'Under Repair'),
    ('ready', 'Ready'),
    ('redeployed', 'Redeployed'),
    ('closed', 'Closed'),
]

RMA_TRANSITIONS = {
    'new': 'approved',
    'approved': 'in_transit',
    'in_transit': 'received',
    'received': 'under_repair',
    'under_repair': 'ready',
    'ready': 'redeployed',
    'redeployed': 'closed',
}


class HelpdeskTicket(models.Model):
    _inherit = 'helpdesk.ticket'

    user_id = fields.Many2one(
        'res.users',
        string='Assigned to',
        compute='_compute_user_and_stage_ids',
        store=True,
        readonly=False,
        tracking=True,
        domain=lambda self: self._troc_user_id_domain(),
    )

    troc_is_rma = fields.Boolean(default=False, index=True)
    troc_lot_id = fields.Many2one('stock.lot', string='Equipment Serial')
    troc_lot_name = fields.Char(
        related='troc_lot_id.name',
        store=True,
        readonly=True,
        string='Serial Number',
    )
    troc_store_id = fields.Many2one('troc.store', string='Store')
    troc_program_id = fields.Many2one(
        'troc.retail.program',
        related='troc_store_id.program_id',
        store=True,
    )
    troc_company_id = fields.Many2one(
        'res.company',
        related='troc_program_id.company_id',
        store=True,
        index=True,
    )
    troc_failure_type = fields.Selection(
        selection=[
            ('no_power', 'No Power'),
            ('screen', 'Screen Issue'),
            ('connectivity', 'Connectivity'),
            ('other', 'Other'),
        ],
    )
    troc_rma_stage = fields.Selection(
        selection=TROC_RMA_STAGES,
        default='new',
        tracking=True,
        string='RMA Stage',
    )
    troc_return_picking_id = fields.Many2one('stock.picking', copy=False)
    troc_redeploy_picking_id = fields.Many2one('stock.picking', copy=False)
    troc_picking_ids = fields.Many2many(
        'stock.picking',
        'helpdesk_ticket_troc_picking_rel',
        'ticket_id',
        'picking_id',
        string='Stock Transfers',
    )
    troc_picking_count = fields.Integer(compute='_compute_troc_picking_count')

    @api.model
    def _troc_user_id_domain(self):
        group_ids = []
        group_helpdesk = self.env.ref('helpdesk.group_helpdesk_user', raise_if_not_found=False)
        group_support = self.env.ref('troc_field_equipment.group_troc_support', raise_if_not_found=False)
        if group_helpdesk:
            group_ids.append(group_helpdesk.id)
        if group_support:
            group_ids.append(group_support.id)
        return [('groups_id', 'in', group_ids or [0])]

    @api.depends('team_id')
    def _compute_user_and_stage_ids(self):
        rma_tickets = self.filtered('troc_is_rma')
        other_tickets = self - rma_tickets
        if other_tickets:
            super(HelpdeskTicket, other_tickets)._compute_user_and_stage_ids()
        for ticket in rma_tickets.filtered(lambda t: t.team_id):
            if not ticket.stage_id or ticket.stage_id not in ticket.team_id.stage_ids:
                ticket.stage_id = ticket.team_id._determine_stage()[ticket.team_id.id]

    @api.model_create_multi
    def create(self, vals_list):
        tickets = super().create(vals_list)
        if self.env.context.get('troc_skip_auto_assign'):
            rma_tickets = tickets.filtered('troc_is_rma')
            if rma_tickets:
                rma_tickets.sudo().write({'user_id': False})
        return tickets

    @api.depends('troc_picking_ids')
    def _compute_troc_picking_count(self):
        for ticket in self:
            ticket.troc_picking_count = len(ticket.troc_picking_ids)

    def action_view_troc_pickings(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Stock Transfers'),
            'res_model': 'stock.picking',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.troc_picking_ids.ids)],
        }

    def _troc_check_stage(self, expected_stages):
        self.ensure_one()
        if self.troc_rma_stage not in expected_stages:
            raise UserError(_(
                'Invalid RMA stage. Current: %(current)s, expected one of: %(expected)s',
                current=troc_selection_label(self, 'troc_rma_stage', self.troc_rma_stage),
                expected=', '.join(
                    troc_selection_label(self, 'troc_rma_stage', s) for s in expected_stages
                ),
            ))

    def _troc_link_picking(self, picking):
        self.ensure_one()
        self.write({
            'troc_picking_ids': [(4, picking.id)],
        })
        if picking.troc_picking_kind == 'return':
            self.troc_return_picking_id = picking.id
        elif picking.troc_picking_kind == 'redeploy':
            self.troc_redeploy_picking_id = picking.id

    def _troc_create_return_picking(self):
        self.ensure_one()
        if self.troc_return_picking_id:
            return self.troc_return_picking_id
        lot = self.troc_lot_id
        store = self.troc_store_id
        if not lot or not store or not store.stock_location_id:
            raise UserError(_('Missing serial or store location for return picking.'))
        profile = self.env['troc.field.ops.profile']._troc_resolve_field_ops(ticket=self)
        transit = profile.warehouse_id.troc_transit_location_id
        picking = self.env['stock.picking']._troc_create_serial_picking(
            lot,
            store.stock_location_id,
            transit,
            'return',
            ticket=self,
        )
        self._troc_link_picking(picking)
        self.message_post(body=_('Return picking created: %s', picking.name))
        return picking

    def _troc_receive_at_repair(self):
        self.ensure_one()
        lot = self.troc_lot_id
        profile = self.env['troc.field.ops.profile']._troc_resolve_field_ops(ticket=self)
        transit = profile.warehouse_id.troc_transit_location_id
        repair = profile.warehouse_id.troc_repair_location_id
        picking = self.env['stock.picking']._troc_create_serial_picking(
            lot,
            transit,
            repair,
            'repair_in',
            ticket=self,
        )
        self._troc_link_picking(picking)
        self.message_post(body=_('Equipment received at repair center: %s', picking.name))
        return picking

    def _troc_create_redeploy_picking(self, target_store):
        self.ensure_one()
        if self.troc_redeploy_picking_id:
            return self.troc_redeploy_picking_id
        lot = self.troc_lot_id
        profile = self.env['troc.field.ops.profile']._troc_resolve_field_ops(ticket=self)
        repair = profile.warehouse_id.troc_repair_location_id
        if not target_store.stock_location_id:
            raise UserError(_('Target store has no stock location.'))
        picking = self.env['stock.picking']._troc_create_serial_picking(
            lot,
            repair,
            target_store.stock_location_id,
            'redeploy',
            ticket=self,
        )
        self._troc_link_picking(picking)
        lot.write({
            'troc_current_store_id': target_store.id,
            'troc_program_id': target_store.program_id.id,
        })
        self.message_post(body=_('Redeploy picking created: %s → Store #%s', picking.name, target_store.store_number))
        return picking

    def _troc_serialize_portal(self):
        self.ensure_one()
        user = self.env.user
        is_support = user.has_group('troc_field_equipment.group_troc_support')
        return {
            'id': self.id,
            'name': self.name,
            'stage': self.troc_rma_stage,
            'stage_label': troc_selection_label(self, 'troc_rma_stage', self.troc_rma_stage),
            'failure_type': self.troc_failure_type,
            'failure_type_label': troc_selection_label(
                self, 'troc_failure_type', self.troc_failure_type,
            ),
            'lot_name': self.troc_lot_name,
            'lot_id': self.troc_lot_id.id if self.troc_lot_id else None,
            'store_id': self.troc_store_id.id if self.troc_store_id else None,
            'store_number': self.troc_store_id.store_number if self.troc_store_id else None,
            'program': self.troc_program_id.name if self.troc_program_id else None,
            'program_id': self.troc_program_id.id if self.troc_program_id else None,
            'description': self.description or '',
            'create_date': fields.Datetime.to_string(self.create_date),
            'write_date': fields.Datetime.to_string(self.write_date),
            'user_id': self.user_id.id if self.user_id else None,
            'assigned_user_name': self.user_id.name if self.user_id else None,
            'is_mine': bool(self.user_id and self.user_id == user),
            'is_unassigned': not bool(self.user_id),
            'can_claim': is_support and not self.user_id,
            'can_act': is_support and (not self.user_id or self.user_id == user),
        }

    def _troc_portal_active_store(self):
        return self.env.user._troc_portal_active_store()

    def _troc_portal_support_can_access(self):
        self.ensure_one()
        user = self.env.user
        if not user.has_group('troc_field_equipment.group_troc_support'):
            return True
        return not self.user_id or self.user_id == user

    def _troc_portal_claim_if_unassigned(self):
        self.ensure_one()
        user = self.env.user
        if not user.has_group('troc_field_equipment.group_troc_support'):
            return
        if self.user_id and self.user_id != user:
            raise UserError(_('This ticket is assigned to another technician.'))
        if not self.user_id:
            self.env.cr.execute(
                'SELECT user_id FROM helpdesk_ticket WHERE id = %s FOR UPDATE',
                [self.id],
            )
            row = self.env.cr.fetchone()
            if row and row[0]:
                raise UserError(_('This ticket was just claimed by another technician.'))
            self.sudo().write({'user_id': user.id})

    @api.model
    def _troc_portal_rma_domain(self, open_only=False, closed_only=False):
        domain = [('troc_is_rma', '=', True)]
        user = self.env.user
        if user.has_group('troc_field_equipment.group_troc_ambassador'):
            active_store = user._troc_portal_active_store()
            if active_store:
                domain.append(('troc_store_id', '=', active_store.id))
        if open_only:
            domain.append(('troc_rma_stage', '!=', 'closed'))
        elif closed_only:
            domain.append(('troc_rma_stage', '=', 'closed'))
        return domain

    @api.model
    def portal_get_rma_counts(self):
        user = self.env.user
        if user.has_group('troc_field_equipment.group_troc_support'):
            open_base = [('troc_is_rma', '=', True), ('troc_rma_stage', '!=', 'closed')]
            return {
                'queue': self.search_count(open_base + [('user_id', '=', False)]),
                'my_cases': self.search_count(open_base + [('user_id', '=', user.id)]),
                'open': self.search_count(open_base),
                'closed': self.search_count([
                    ('troc_is_rma', '=', True),
                    ('troc_rma_stage', '=', 'closed'),
                ]),
            }
        open_domain = self._troc_portal_rma_domain(open_only=True)
        closed_domain = self._troc_portal_rma_domain(closed_only=True)
        return {
            'open': self.search_count(open_domain),
            'closed': self.search_count(closed_domain),
        }

    @api.model
    def portal_create_rma(self, lot_id, failure_type, description):
        user = self.env.user
        lot = self.env['stock.lot'].browse(lot_id)
        if not lot.exists():
            raise UserError(_('Equipment not found.'))
        active_store = user._troc_portal_active_store()
        if active_store and lot.troc_current_store_id != active_store:
            raise UserError(_('You can only report issues for equipment at your store.'))
        existing = self.search([
            ('troc_is_rma', '=', True),
            ('troc_lot_id', '=', lot.id),
            ('troc_rma_stage', 'not in', ['closed']),
        ], limit=1)
        if existing:
            raise UserError(_('An open RMA already exists for this serial.'))
        store = lot.troc_current_store_id
        if not store:
            raise UserError(_('Equipment must be assigned to a store to open an RMA.'))
        profile = self.env['troc.field.ops.profile']._troc_resolve_field_ops(store=store)
        team = profile.helpdesk_team_id
        ticket = self.with_context(troc_skip_auto_assign=True).create({
            'name': _('RMA: %s', lot.name),
            'description': description or '',
            'team_id': team.id,
            'troc_is_rma': True,
            'troc_lot_id': lot.id,
            'troc_store_id': lot.troc_current_store_id.id,
            'troc_failure_type': failure_type,
            'troc_rma_stage': 'new',
            'user_id': False,
        })
        return ticket._troc_serialize_portal()

    @api.model
    def portal_get_my_rmas(self):
        domain = self._troc_portal_rma_domain()
        tickets = self.search(domain, order='create_date desc')
        return [t._troc_serialize_portal() for t in tickets]

    @api.model
    def portal_get_support_queue(self, filters=None):
        domain = [
            ('troc_is_rma', '=', True),
            ('troc_rma_stage', '!=', 'closed'),
            ('user_id', '=', False),
        ]
        filters = filters or {}
        if filters.get('stage'):
            domain.append(('troc_rma_stage', '=', filters['stage']))
        if filters.get('store_id'):
            domain.append(('troc_store_id', '=', int(filters['store_id'])))
        if filters.get('failure_type'):
            domain.append(('troc_failure_type', '=', filters['failure_type']))
        if filters.get('q'):
            q = filters['q'].strip()
            domain.append('|')
            domain.append(('troc_lot_name', 'ilike', q))
            domain.append(('name', 'ilike', q))
        tickets = self.search(domain, order='create_date desc', limit=200)
        return [t._troc_serialize_portal() for t in tickets]

    @api.model
    def portal_get_my_assigned_rmas(self, filters=None):
        user = self.env.user
        domain = [
            ('troc_is_rma', '=', True),
            ('troc_rma_stage', '!=', 'closed'),
            ('user_id', '=', user.id),
        ]
        filters = filters or {}
        if filters.get('stage'):
            domain.append(('troc_rma_stage', '=', filters['stage']))
        if filters.get('q'):
            q = filters['q'].strip()
            domain.append('|')
            domain.append(('troc_lot_name', 'ilike', q))
            domain.append(('name', 'ilike', q))
        tickets = self.search(domain, order='create_date desc', limit=200)
        return [t._troc_serialize_portal() for t in tickets]

    @api.model
    def portal_get_closed_rmas(self, limit=50, offset=0):
        tickets = self.search(
            self._troc_portal_rma_domain(closed_only=True),
            order='create_date desc',
            limit=limit,
            offset=offset,
        )
        return [t._troc_serialize_portal() for t in tickets]

    @api.model
    def portal_get_dashboard_stats(self):
        user = self.env.user
        if user.has_group('troc_field_equipment.group_troc_ambassador'):
            store = user._troc_portal_active_store()
            if not store:
                return {'role': 'ambassador', 'equipment_total': 0, 'rma_open': 0, 'equipment_in_repair': 0}
            lots = self.env['stock.lot'].search([
                ('troc_current_store_id', '=', store.id),
            ])
            open_rmas = self.search(self._troc_portal_rma_domain(open_only=True))
            in_repair = lots.filtered(lambda l: l.troc_equipment_state == 'in_repair')
            return {
                'role': 'ambassador',
                'equipment_total': len(lots),
                'rma_open': len(open_rmas),
                'equipment_in_repair': len(in_repair),
            }
        open_domain = [('troc_is_rma', '=', True), ('troc_rma_stage', '!=', 'closed')]
        tickets = self.search(open_domain)
        by_stage = {}
        for stage, _label in TROC_RMA_STAGES:
            if stage != 'closed':
                by_stage[stage] = len(tickets.filtered(lambda t: t.troc_rma_stage == stage))
        queue = tickets.filtered(lambda t: not t.user_id)
        new_tickets = queue.filtered(lambda t: t.troc_rma_stage == 'new')
        oldest_new_hours = None
        if new_tickets:
            oldest = min(new_tickets.mapped('create_date'))
            delta = fields.Datetime.now() - oldest
            oldest_new_hours = int(delta.total_seconds() // 3600)
        return {
            'role': 'support',
            'queue_total': len(queue),
            'my_cases_total': len(tickets.filtered(lambda t: t.user_id == user)),
            'by_stage': by_stage,
            'oldest_new_hours': oldest_new_hours,
        }

    @api.model
    def portal_search(self, query, limit=10):
        query = (query or '').strip()
        if len(query) < 2:
            return {'equipment': [], 'rmas': []}
        user = self.env.user
        lot_domain = [('name', 'ilike', query)]
        rma_domain = self._troc_portal_rma_domain()
        rma_domain.append('|')
        rma_domain.append(('troc_lot_name', 'ilike', query))
        rma_domain.append(('name', 'ilike', query))
        if user.has_group('troc_field_equipment.group_troc_ambassador'):
            active_store = user._troc_portal_active_store()
            if active_store:
                lot_domain.append(('troc_current_store_id', '=', active_store.id))
        lots = self.env['stock.lot'].search(lot_domain, limit=limit)
        tickets = self.search(rma_domain, limit=limit, order='create_date desc')
        return {
            'equipment': [{
                'id': lot.id,
                'name': lot.name,
                'state': lot.troc_equipment_state,
            } for lot in lots],
            'rmas': [{
                'id': t.id,
                'name': t.name,
                'lot_name': t.troc_lot_name,
                'stage': t.troc_rma_stage,
            } for t in tickets],
        }

    @api.model
    def portal_get_rma_detail(self, ticket_id):
        ticket = self.browse(ticket_id)
        if not ticket.exists() or not ticket.troc_is_rma:
            raise UserError(_('RMA ticket not found.'))
        user = self.env.user
        if user.has_group('troc_field_equipment.group_troc_ambassador'):
            active_store = user._troc_portal_active_store()
            if not active_store or ticket.troc_store_id != active_store:
                raise UserError(_('Access denied.'))
        elif user.has_group('troc_field_equipment.group_troc_support'):
            if not ticket._troc_portal_support_can_access():
                raise UserError(_('Access denied.'))
        return ticket._troc_serialize_portal()

    def _troc_portal_timeline_body(self, message):
        body = html_to_inner_content(message.body or '').strip()
        if body:
            return body
        if message.subtype_id:
            return (message.subtype_id.description or message.subtype_id.name or '').strip()
        return ''

    @api.model
    def portal_get_rma_timeline(self, ticket_id):
        ticket = self.browse(ticket_id)
        if not ticket.exists() or not ticket.troc_is_rma:
            raise UserError(_('RMA ticket not found.'))
        user = self.env.user
        if user.has_group('troc_field_equipment.group_troc_ambassador'):
            active_store = user._troc_portal_active_store()
            if not active_store or ticket.troc_store_id != active_store:
                raise UserError(_('Access denied.'))
        elif user.has_group('troc_field_equipment.group_troc_support'):
            if not ticket._troc_portal_support_can_access():
                raise UserError(_('Access denied.'))
        messages = ticket.message_ids.filtered(
            lambda m: m.message_type in ('notification', 'comment')
        ).sorted('date', reverse=True)
        return [{
            'date': fields.Datetime.to_string(msg.date),
            'author': msg.author_id.name if msg.author_id else '',
            'body': self._troc_portal_timeline_body(msg),
            'subtype': msg.subtype_id.name if msg.subtype_id else '',
        } for msg in messages[:50]]

    def portal_action_claim(self):
        self.ensure_one()
        if not self.env.user.has_group('troc_field_equipment.group_troc_support'):
            raise UserError(_('Only support technicians can claim tickets.'))
        self._troc_portal_claim_if_unassigned()
        return self._troc_serialize_portal()

    def portal_action_approve(self):
        self.ensure_one()
        self._troc_portal_claim_if_unassigned()
        self._troc_check_stage(['new'])
        picking = self.sudo()._troc_create_return_picking()
        self.troc_rma_stage = 'approved'
        return {'stage': self.troc_rma_stage, 'picking_id': picking.id, 'picking_name': picking.name}

    def portal_action_mark_received(self):
        self.ensure_one()
        self._troc_portal_claim_if_unassigned()
        self._troc_check_stage(['approved', 'in_transit'])
        picking = self.sudo()._troc_receive_at_repair()
        self.troc_rma_stage = 'received'
        return {'stage': self.troc_rma_stage, 'picking_id': picking.id, 'picking_name': picking.name}

    def portal_action_start_repair(self):
        self.ensure_one()
        self._troc_portal_claim_if_unassigned()
        self._troc_check_stage(['received'])
        self.troc_rma_stage = 'under_repair'
        return {'stage': self.troc_rma_stage}

    def portal_action_mark_ready(self):
        self.ensure_one()
        self._troc_portal_claim_if_unassigned()
        self._troc_check_stage(['under_repair'])
        self.troc_rma_stage = 'ready'
        if self.troc_lot_id:
            self.troc_lot_id.sudo().write({'troc_equipment_state': 'ready'})
        return {'stage': self.troc_rma_stage}

    def portal_action_redeploy(self, store_id):
        self.ensure_one()
        self._troc_portal_claim_if_unassigned()
        self._troc_check_stage(['ready'])
        store = self.env['troc.store'].browse(store_id)
        if not store.exists():
            raise UserError(_('Target store not found.'))
        picking = self.sudo()._troc_create_redeploy_picking(store)
        self.troc_rma_stage = 'redeployed'
        return {
            'stage': self.troc_rma_stage,
            'picking_id': picking.id,
            'picking_name': picking.name,
            'store_id': store.id,
        }

    def portal_action_close(self):
        self.ensure_one()
        self._troc_portal_claim_if_unassigned()
        self._troc_check_stage(['redeployed'])
        self.troc_rma_stage = 'closed'
        return {'stage': self.troc_rma_stage}

    # Backend mirror actions
    def action_troc_approve(self):
        return self.portal_action_approve()

    def action_troc_mark_received(self):
        return self.portal_action_mark_received()

    def action_troc_start_repair(self):
        return self.portal_action_start_repair()

    def action_troc_mark_ready(self):
        return self.portal_action_mark_ready()

    def action_troc_close(self):
        return self.portal_action_close()
