# -*- coding: utf-8 -*-
{
    'name': 'Smart Equipment Theme',
    'description': 'T-ROC field equipment portal theme with AppShell OWL, design tokens and multisite support',
    'category': 'Theme/Corporate',
    'summary': 'Field equipment portal, RMA workflow, light/dark mode, EN/ES',
    'sequence': 150,
    'version': '18.0.1.0.0',
    'depends': [
        'website',
        'portal',
        'auth_signup',
        'troc_field_equipment',
    ],
    'data': [
        'data/generate_primary_template.xml',
        'data/ir_asset.xml',
        'views/portal_templates.xml',
        'views/auth_templates.xml',
    ],
    'demo': [
        'demo/theme_smart_equipment_demo.xml',
    ],
    'images': [
        'static/description/theme_smart_equipment.svg',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
    'auto_install': False,
}
