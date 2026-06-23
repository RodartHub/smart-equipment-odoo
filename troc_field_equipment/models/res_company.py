# -*- coding: utf-8 -*-

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    troc_field_ops_profile_id = fields.Many2one(
        'troc.field.ops.profile',
        string='Field Ops Profile',
        compute='_compute_troc_field_ops_profile_id',
    )
    troc_field_ops_profile_count = fields.Integer(
        compute='_compute_troc_field_ops_profile_id',
    )

    def _compute_troc_field_ops_profile_id(self):
        Profile = self.env['troc.field.ops.profile']
        for company in self:
            profiles = Profile.search([('company_id', '=', company.id)])
            company.troc_field_ops_profile_count = len(profiles)
            company.troc_field_ops_profile_id = (
                profiles.id if len(profiles) == 1 else False
            )

    def action_view_troc_field_ops_profile(self):
        self.ensure_one()
        action = {
            'type': 'ir.actions.act_window',
            'name': self.env._('Field Ops Profiles'),
            'res_model': 'troc.field.ops.profile',
            'domain': [('company_id', '=', self.id)],
            'context': {'default_company_id': self.id},
        }
        if self.troc_field_ops_profile_count == 1:
            action['view_mode'] = 'form'
            action['res_id'] = self.troc_field_ops_profile_id.id
        else:
            action['view_mode'] = 'list,form'
        return action
