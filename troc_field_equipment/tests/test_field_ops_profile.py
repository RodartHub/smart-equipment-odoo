# -*- coding: utf-8 -*-

from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError, ValidationError


@tagged('post_install', '-at_install')
class TestTrocFieldOpsProfile(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from odoo.addons.troc_field_equipment import _ensure_demo_field_ops_profile
        cls.demo_profile = _ensure_demo_field_ops_profile(cls.env)
        cls.program = cls.env.ref('troc_field_equipment.program_tcl_walmart')
        cls.store474 = cls.env.ref('troc_field_equipment.store_474')

    def test_create_profile_provisions_resources(self):
        company = self.env['res.company'].create({'name': 'Acme Test Co'})
        profile = self.env['troc.field.ops.profile'].create({
            'name': 'Acme US Field Ops',
            'company_id': company.id,
        })
        self.assertEqual(profile.state, 'ready')
        self.assertEqual(profile.warehouse_id.name, profile.name)
        self.assertTrue(profile.warehouse_id.troc_is_field_ops)
        self.assertTrue(profile.helpdesk_team_id)
        self.assertFalse(profile.helpdesk_team_id.auto_assignment)
        warehouse = profile.warehouse_id
        self.assertTrue(warehouse.troc_stores_parent_location_id)
        self.assertTrue(warehouse.troc_transit_location_id)
        self.assertTrue(warehouse.troc_repair_location_id)
        self.assertEqual(
            warehouse.troc_stores_parent_location_id.company_id,
            company,
        )

    def test_multiple_profiles_per_company(self):
        company = self.env['res.company'].create({'name': 'Beta Test Co'})
        profile_a = self.env['troc.field.ops.profile'].create({
            'name': 'Beta Profile A',
            'company_id': company.id,
        })
        profile_b = self.env['troc.field.ops.profile'].create({
            'name': 'Beta Profile B',
            'company_id': company.id,
        })
        self.assertNotEqual(profile_a.warehouse_id, profile_b.warehouse_id)
        self.assertEqual(profile_a.company_id, profile_b.company_id)

    def test_rename_profile_syncs_warehouse_name(self):
        company = self.env['res.company'].create({'name': 'Rename Test Co'})
        profile = self.env['troc.field.ops.profile'].create({
            'name': 'Original Name',
            'company_id': company.id,
        })
        profile.write({'name': 'Updated Name'})
        self.assertEqual(profile.name, 'Updated Name')
        self.assertEqual(profile.warehouse_id.name, 'Updated Name')

    def test_program_requires_profile_to_activate(self):
        company = self.env['res.company'].create({'name': 'Gamma Test Co'})
        program = self.env['troc.retail.program'].create({
            'name': 'Gamma Program',
            'brand': 'Brand',
            'retailer': 'Retailer',
            'company_id': company.id,
            'field_ops_profile_id': False,
        })
        with self.assertRaises(ValidationError):
            program.write({'state': 'active'})

    def test_rma_approve_uses_profile_locations(self):
        from odoo.addons.troc_field_equipment import normalize_support_users
        normalize_support_users(self.env)
        support = self.env.ref('troc_field_equipment.user_support')
        lot = self.env['stock.lot'].search([('name', '=', 'SN-TCL-001')], limit=1)
        self.env['helpdesk.ticket'].search([
            ('troc_lot_id', '=', lot.id),
            ('troc_rma_stage', '!=', 'closed'),
        ]).write({'troc_rma_stage': 'closed'})
        ticket_data = self.env['helpdesk.ticket'].with_user(
            self.env.ref('troc_field_equipment.user_ambassador474'),
        ).portal_create_rma(lot.id, 'screen', 'Profile location test')
        ticket = self.env['helpdesk.ticket'].browse(ticket_data['id'])
        result = ticket.with_user(support).portal_action_approve()
        picking = self.env['stock.picking'].browse(result['picking_id'])
        profile = self.demo_profile
        self.assertEqual(
            picking.location_dest_id,
            profile.warehouse_id.troc_transit_location_id,
        )

    def test_deploy_wizard_uses_profile_lot_stock(self):
        lot = self.env['stock.lot'].search([('name', '=', 'SN-TCL-003')], limit=1)
        wizard = self.env['troc.deploy.wizard'].create({
            'lot_id': lot.id,
            'store_id': self.store474.id,
        })
        wizard.action_deploy()
        picking = self.env['stock.picking'].search([
            ('troc_lot_id', '=', lot.id),
            ('troc_picking_kind', '=', 'deploy'),
        ], order='id desc', limit=1)
        self.assertEqual(
            picking.location_id,
            self.demo_profile.warehouse_id.lot_stock_id,
        )

    def test_support_record_rule_company_isolation(self):
        company_a = self.env.company
        company_b = self.env['res.company'].create({'name': 'Other Company'})
        profile_b = self.env['troc.field.ops.profile'].create({
            'name': 'Other Field Ops',
            'company_id': company_b.id,
        })
        program_b = self.env['troc.retail.program'].create({
            'name': 'Other Program',
            'brand': 'Other',
            'retailer': 'Other',
            'company_id': company_b.id,
            'field_ops_profile_id': profile_b.id,
            'state': 'active',
        })
        store_b = self.env['troc.store'].create({
            'name': 'Other Store',
            'store_number': '9999',
            'program_id': program_b.id,
        })
        product = self.env.ref('troc_field_equipment.product_kiosk_x1')
        lot_b = self.env['stock.lot'].create({
            'name': 'SN-OTHER-001',
            'product_id': product.id,
            'company_id': company_b.id,
            'troc_current_store_id': store_b.id,
            'troc_program_id': program_b.id,
        })
        ticket_b = self.env['helpdesk.ticket'].with_context(
            troc_skip_auto_assign=True,
        ).create({
            'name': 'RMA: SN-OTHER-001',
            'team_id': profile_b.helpdesk_team_id.id,
            'troc_is_rma': True,
            'troc_lot_id': lot_b.id,
            'troc_store_id': store_b.id,
            'troc_rma_stage': 'new',
        })
        support_a = self.env['res.users'].create({
            'name': 'Support A',
            'login': 'support_a@demo.troc',
            'company_id': company_a.id,
            'company_ids': [(6, 0, [company_a.id])],
            'groups_id': [(6, 0, [
                self.env.ref('troc_field_equipment.group_troc_support').id,
            ])],
        })
        visible = self.env['helpdesk.ticket'].with_user(support_a).search([
            ('id', '=', ticket_b.id),
        ])
        self.assertFalse(visible)
