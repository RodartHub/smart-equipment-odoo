# -*- coding: utf-8 -*-
{
    'name': 'T-ROC Field Equipment',
    'version': '18.0.1.2.0',
    'category': 'Inventory/Inventory',
    'summary': 'Retail field equipment lifecycle, RMA and portal (T-ROC demo)',
    'description': """
        Demo module for T-ROC retail field operations:
        deploy serialized equipment to stores, RMA via helpdesk, OWL portals.
    """,
    'author': 'Smart Retail',
    'license': 'LGPL-3',
    'depends': [
        'stock',
        'helpdesk',
        'portal',
        'website',
        'mail',
        'web',
    ],
    'data': [
        'security/troc_security.xml',
        'security/ir.model.access.csv',
        'security/troc_rules.xml',
        'data/stock_locations.xml',
        'data/helpdesk_data.xml',
        'data/troc_bootstrap.xml',
        'views/troc_field_ops_profile_views.xml',
        'views/troc_program_views.xml',
        'views/stock_warehouse_views.xml',
        'views/res_company_views.xml',
        'views/troc_store_views.xml',
        'views/stock_lot_views.xml',
        'views/helpdesk_ticket_views.xml',
        'views/troc_deploy_wizard_views.xml',
        'views/menu.xml',
        'views/res_users_views.xml',
    ],
    'demo': [
        'demo/troc_demo.xml',
    ],
    'pre_init_hook': 'pre_init_hook',
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': True,
}
