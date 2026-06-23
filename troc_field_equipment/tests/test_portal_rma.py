# -*- coding: utf-8 -*-

from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError


@tagged('post_install', '-at_install')
class TestTrocPortalRma(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from odoo.addons.troc_field_equipment import (
            normalize_support_users,
            _migrate_troc_store_id,
            _ensure_demo_field_ops_profile,
        )
        normalize_support_users(cls.env)
        _migrate_troc_store_id(cls.env)
        _ensure_demo_field_ops_profile(cls.env)
        cls.amb474 = cls.env.ref('troc_field_equipment.user_ambassador474')
        cls.amb1201 = cls.env.ref('troc_field_equipment.user_ambassador1201')
        cls.support = cls.env.ref('troc_field_equipment.user_support')
        cls.store474 = cls.env.ref('troc_field_equipment.store_474')
        cls.store1201 = cls.env.ref('troc_field_equipment.store_1201')
        cls.store474.ambassador_user_ids = [(4, cls.amb474.id)]
        cls.store1201.ambassador_user_ids = [(4, cls.amb1201.id)]
        if not cls.amb474.troc_active_store_id:
            cls.amb474.troc_active_store_id = cls.store474.id
        if not cls.amb1201.troc_active_store_id:
            cls.amb1201.troc_active_store_id = cls.store1201.id
        cls.env['troc.store']._load_demo_inventory()
        cls.support2 = cls.env['res.users'].create({
            'name': 'Support Two',
            'login': 'support2@demo.troc',
            'groups_id': [(6, 0, [
                cls.env.ref('troc_field_equipment.group_troc_support').id,
            ])],
        })

    def _create_open_rma(self, lot_name='SN-TCL-002'):
        lot = self.env['stock.lot'].search([('name', '=', lot_name)], limit=1)
        self.env['helpdesk.ticket'].search([
            ('troc_lot_id', '=', lot.id),
            ('troc_rma_stage', '!=', 'closed'),
        ]).write({'troc_rma_stage': 'closed'})
        return self.env['helpdesk.ticket'].with_user(self.amb474).portal_create_rma(
            lot.id, 'screen', 'Test RMA'
        )

    def test_ambassador_equipment_isolation(self):
        self.env['troc.store']._load_demo_inventory()
        self.amb474.troc_active_store_id = self.store474.id
        self.amb1201.troc_active_store_id = self.store1201.id
        eq474 = self.env['stock.lot'].with_user(self.amb474).portal_get_my_equipment()
        names474 = {e['name'] for e in eq474}
        self.assertIn('SN-TCL-001', names474)
        self.assertNotIn('SN-TCL-004', names474)

        eq1201 = self.env['stock.lot'].with_user(self.amb1201).portal_get_my_equipment()
        names1201 = {e['name'] for e in eq1201}
        self.assertIn('SN-TCL-004', names1201)
        self.assertNotIn('SN-TCL-001', names1201)

    def test_portal_create_rma_no_assignee(self):
        result = self._create_open_rma()
        ticket = self.env['helpdesk.ticket'].browse(result['id'])
        self.assertFalse(ticket.user_id)
        self.assertEqual(result['stage'], 'new')

    def test_support_queue_unassigned_only(self):
        created = self._create_open_rma()
        queue = self.env['helpdesk.ticket'].with_user(self.support).portal_get_support_queue()
        ids = {t['id'] for t in queue}
        self.assertIn(created['id'], ids)
        for ticket in queue:
            self.assertTrue(ticket['is_unassigned'])

    def test_my_assigned_rmas(self):
        created = self._create_open_rma()
        ticket = self.env['helpdesk.ticket'].browse(created['id'])
        ticket.with_user(self.support).portal_action_claim()
        my_cases = self.env['helpdesk.ticket'].with_user(self.support).portal_get_my_assigned_rmas()
        self.assertTrue(any(t['id'] == ticket.id for t in my_cases))
        queue = self.env['helpdesk.ticket'].with_user(self.support).portal_get_support_queue()
        self.assertNotIn(ticket.id, {t['id'] for t in queue})

    def test_claim_and_auto_claim_on_approve(self):
        created = self._create_open_rma('SN-TCL-001')
        ticket = self.env['helpdesk.ticket'].browse(created['id'])
        data = ticket.with_user(self.support).portal_action_claim()
        self.assertTrue(data['is_mine'])
        self.assertEqual(ticket.user_id, self.support)

        created2 = self._create_open_rma('SN-TCL-002')
        ticket2 = self.env['helpdesk.ticket'].browse(created2['id'])
        ticket2.with_user(self.support2).portal_action_approve()
        self.assertEqual(ticket2.user_id, self.support2)

    def test_block_foreign_ticket_access(self):
        created = self._create_open_rma()
        ticket = self.env['helpdesk.ticket'].browse(created['id'])
        ticket.with_user(self.support).portal_action_claim()
        with self.assertRaises(UserError):
            self.env['helpdesk.ticket'].with_user(self.support2).portal_get_rma_detail(
                ticket.id
            )

    def test_ambassador_my_rmas_with_repair_lot(self):
        rmas = self.env['helpdesk.ticket'].with_user(self.amb474).portal_get_my_rmas()
        self.assertTrue(any(r['lot_name'] == 'SN-TCL-005' for r in rmas))

    def test_portal_rma_counts_support(self):
        counts = self.env['helpdesk.ticket'].with_user(self.support).portal_get_rma_counts()
        self.assertIn('queue', counts)
        self.assertIn('my_cases', counts)
        self.assertIn('open', counts)

    def test_portal_rma_counts_ambassador(self):
        counts474 = self.env['helpdesk.ticket'].with_user(self.amb474).portal_get_rma_counts()
        self.assertIn('open', counts474)
        self.assertNotIn('queue', counts474)

    def test_serialize_portal_assignment_fields(self):
        ticket = self.env['helpdesk.ticket'].search([
            ('troc_is_rma', '=', True),
        ], limit=1)
        data = ticket._troc_serialize_portal()
        for field in ('user_id', 'assigned_user_name', 'is_mine', 'is_unassigned', 'can_claim', 'can_act'):
            self.assertIn(field, data)

    def test_support_mark_ready_updates_lot_state(self):
        created = self._create_open_rma('SN-TCL-003')
        ticket = self.env['helpdesk.ticket'].browse(created['id'])
        ticket.with_user(self.support).portal_action_claim()
        ticket.write({'troc_rma_stage': 'under_repair'})
        ticket.troc_lot_id.troc_equipment_state = 'in_repair'
        result = ticket.with_user(self.support).portal_action_mark_ready()
        self.assertEqual(result['stage'], 'ready')
        self.assertEqual(ticket.troc_lot_id.troc_equipment_state, 'ready')
