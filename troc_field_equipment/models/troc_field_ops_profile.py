# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class TrocFieldOpsProfile(models.Model):
    _name = 'troc.field.ops.profile'
    _description = 'T-ROC Field Ops Profile'
    _inherits = {'stock.warehouse': 'warehouse_id'}
    _order = 'name'

    warehouse_id = fields.Many2one(
        'stock.warehouse',
        string='Field Ops Warehouse',
        required=True,
        ondelete='cascade',
        index=True,
    )
    helpdesk_team_id = fields.Many2one(
        'helpdesk.team',
        string='Helpdesk Team',
        readonly=True,
        copy=False,
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('ready', 'Ready'),
        ],
        default='draft',
        required=True,
    )
    program_ids = fields.One2many(
        'troc.retail.program',
        'field_ops_profile_id',
        string='Retail Programs',
    )
    program_count = fields.Integer(compute='_compute_program_count')

    def _compute_program_count(self):
        for profile in self:
            profile.program_count = len(profile.program_ids)

    @api.model
    def _troc_next_warehouse_code(self, company):
        code = 'TROC'
        suffix = 2
        Warehouse = self.env['stock.warehouse']
        while Warehouse.search_count([
            ('company_id', '=', company.id),
            ('code', '=', code),
        ]):
            code = f'TROC{suffix}'
            suffix += 1
        return code

    @api.model_create_multi
    def create(self, vals_list):
        prepared = []
        Team = self.env['helpdesk.team']
        admin = self.env.ref('base.user_admin')
        for vals in vals_list:
            vals = dict(vals)
            company = self.env['res.company'].browse(
                vals.get('company_id') or self.env.company.id,
            )
            name = vals.get('name') or _('Field Ops')
            vals.setdefault('company_id', company.id)
            vals.setdefault('name', name)
            vals.setdefault('code', self._troc_next_warehouse_code(company))
            vals['troc_is_field_ops'] = True
            prepared.append(vals)

        profiles = super().create(prepared)
        for profile in profiles:
            team = Team.create({
                'name': _('%s Support', profile.name),
                'company_id': profile.company_id.id,
                'auto_assignment': False,
                'member_ids': [(4, admin.id)],
            })
            profile.write({
                'helpdesk_team_id': team.id,
                'state': 'ready',
            })
        return profiles

    def write(self, vals):
        res = super().write(vals)
        if 'name' in vals:
            for profile in self:
                if profile.helpdesk_team_id:
                    profile.helpdesk_team_id.name = _(
                        '%s Support', profile.name,
                    )
        return res

    def unlink(self):
        teams = self.mapped('helpdesk_team_id')
        for profile in self:
            if profile.program_ids.filtered(lambda p: p.state == 'active'):
                raise ValidationError(_(
                    'Cannot delete profile "%(name)s" while active programs are linked.',
                    name=profile.name,
                ))
        res = super().unlink()
        teams.exists().unlink()
        return res

    def action_view_programs(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Retail Programs'),
            'res_model': 'troc.retail.program',
            'view_mode': 'list,form',
            'domain': [('field_ops_profile_id', '=', self.id)],
        }

    @api.model
    def _troc_resolve_field_ops(self, program=None, ticket=None, store=None):
        """Return the ready field ops profile for a program, ticket, or store."""
        if ticket:
            program = (
                ticket.troc_program_id
                or (ticket.troc_store_id.program_id if ticket.troc_store_id else False)
            )
        elif store:
            program = store.program_id

        profile = program.field_ops_profile_id if program else self.browse()
        if profile:
            profile = profile.sudo()
        if not profile or profile.state != 'ready':
            raise UserError(_(
                'A ready field ops profile is required. '
                'Create one in T-ROC Field Ops → Configuration → Field Ops Profiles before operating.'
            ))
        warehouse = profile.warehouse_id
        if not warehouse or not warehouse.troc_is_field_ops:
            raise UserError(_(
                'The field ops warehouse for profile "%(profile)s" is not configured correctly.',
                profile=profile.name,
            ))
        return profile
