# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class TrocRetailProgram(models.Model):
    _name = 'troc.retail.program'
    _description = 'T-ROC Retail Program'
    _order = 'name'

    name = fields.Char(required=True)
    brand = fields.Char(required=True)
    retailer = fields.Char(required=True)
    date_start = fields.Date()
    date_end = fields.Date()
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('active', 'Active'),
            ('closed', 'Closed'),
        ],
        default='draft',
        required=True,
    )
    store_ids = fields.One2many('troc.store', 'program_id', string='Stores')
    store_count = fields.Integer(compute='_compute_store_count')
    company_id = fields.Many2one(
        'res.company',
        default=lambda self: self.env.company,
        required=True,
    )
    field_ops_profile_id = fields.Many2one(
        'troc.field.ops.profile',
        string='Field Ops Profile',
        domain="[('company_id', '=', company_id), ('state', '=', 'ready')]",
        default=lambda self: self._default_field_ops_profile_id(),
    )

    @api.model
    def _default_field_ops_profile_id(self):
        profiles = self.env['troc.field.ops.profile'].search([
            ('company_id', '=', self.env.company.id),
            ('state', '=', 'ready'),
        ])
        return profiles.id if len(profiles) == 1 else False

    def write(self, vals):
        if vals.get('state') == 'active':
            for program in self:
                profile = program.field_ops_profile_id
                if vals.get('field_ops_profile_id'):
                    profile = self.env['troc.field.ops.profile'].browse(
                        vals['field_ops_profile_id'],
                    )
                if not profile or profile.state != 'ready':
                    raise ValidationError(_(
                        'Cannot activate program "%(name)s" without a ready field ops profile.',
                        name=program.name,
                    ))
        return super().write(vals)

    def _compute_store_count(self):
        for program in self:
            program.store_count = len(program.store_ids)
