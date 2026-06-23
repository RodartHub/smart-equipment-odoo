# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class ResUsers(models.Model):
    _inherit = 'res.users'

    troc_store_ids = fields.Many2many(
        'troc.store',
        'troc_store_ambassador_rel',
        'user_id',
        'store_id',
        string='T-ROC Stores',
    )
    troc_active_store_id = fields.Many2one(
        'troc.store',
        string='Active T-ROC Store',
        domain="[('id', 'in', troc_store_ids)]",
    )
    troc_store_id = fields.Many2one(
        'troc.store',
        string='T-ROC Store',
        related='troc_active_store_id',
        readonly=True,
    )
    troc_role_ambassador = fields.Boolean(
        string='Field Ambassador',
        compute='_compute_troc_roles',
        inverse='_inverse_troc_role_ambassador',
    )
    troc_role_support = fields.Boolean(
        string='Support Technician',
        compute='_compute_troc_roles',
        inverse='_inverse_troc_role_support',
    )
    troc_is_support = fields.Boolean(
        string='T-ROC Support User',
        compute='_compute_troc_is_support',
        store=True,
    )

    @api.depends('groups_id')
    def _compute_troc_roles(self):
        group_ambassador = self.env.ref('troc_field_equipment.group_troc_ambassador')
        group_support = self.env.ref('troc_field_equipment.group_troc_support')
        for user in self:
            user.troc_role_ambassador = group_ambassador in user.groups_id
            user.troc_role_support = group_support in user.groups_id

    @api.depends('groups_id')
    def _compute_troc_is_support(self):
        group_support = self.env.ref('troc_field_equipment.group_troc_support')
        for user in self:
            user.troc_is_support = group_support in user.groups_id

    def _inverse_troc_role_ambassador(self):
        group = self.env.ref('troc_field_equipment.group_troc_ambassador')
        for user in self:
            if user.troc_role_ambassador:
                user.groups_id = [(4, group.id)]
            else:
                user.groups_id = [(3, group.id)]

    def _inverse_troc_role_support(self):
        group = self.env.ref('troc_field_equipment.group_troc_support')
        for user in self:
            if user.troc_role_support:
                user.groups_id = [(4, group.id)]
            else:
                user.groups_id = [(3, group.id)]

    @api.constrains('groups_id')
    def _check_troc_roles_exclusive(self):
        group_ambassador = self.env.ref('troc_field_equipment.group_troc_ambassador')
        group_support = self.env.ref('troc_field_equipment.group_troc_support')
        for user in self:
            if group_ambassador in user.groups_id and group_support in user.groups_id:
                raise ValidationError(_(
                    'A user cannot be both Field Ambassador and Support Technician.'
                ))

    @api.constrains('troc_active_store_id', 'troc_store_ids')
    def _check_troc_active_store(self):
        for user in self:
            if user.troc_active_store_id and user.troc_active_store_id not in user.troc_store_ids:
                raise ValidationError(_(
                    'The active store must be one of the ambassador stores.'
                ))

    def _troc_portal_active_store(self):
        self.ensure_one()
        if self.troc_active_store_id and self.troc_active_store_id in self.troc_store_ids:
            return self.troc_active_store_id
        return self.troc_store_ids[:1]

    def _troc_serialize_store(self, store):
        return {
            'id': store.id,
            'display_name': store.display_name,
            'number': store.store_number,
            'name': store.name,
        }

    @api.model
    def portal_set_active_store(self, store_id):
        user = self.env.user
        if not user.has_group('troc_field_equipment.group_troc_ambassador'):
            raise UserError(_('Only ambassadors can switch stores.'))
        store = self.env['troc.store'].browse(int(store_id))
        if not store.exists() or store not in user.troc_store_ids:
            raise UserError(_('You do not have access to this store.'))
        user.sudo().write({'troc_active_store_id': store.id})
        # Record rules read user.troc_active_store_id; refresh session cache after sudo write.
        self.env.user.invalidate_recordset(['troc_active_store_id'])
        return self.portal_get_user_context()

    @api.model
    def portal_get_user_context(self):
        """JSON-safe portal context for AppShell (role, stores, language)."""
        user = self.env.user
        ctx = {
            'role': 'none',
            'user_name': user.name,
            'lang': self.env.context.get('lang') or user.lang or 'en_US',
        }
        if user.has_group('troc_field_equipment.group_troc_ambassador'):
            ctx['role'] = 'ambassador'
            stores = user.troc_store_ids
            ctx['stores'] = [user._troc_serialize_store(s) for s in stores]
            active = user._troc_portal_active_store()
            if active:
                ctx['active_store'] = user._troc_serialize_store(active)
                ctx['store'] = ctx['active_store']
        elif user.has_group('troc_field_equipment.group_troc_support'):
            ctx['role'] = 'support'
        elif user.has_group('troc_field_equipment.group_troc_manager'):
            ctx['role'] = 'manager'
        return ctx
