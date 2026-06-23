# -*- coding: utf-8 -*-

from odoo import models


class ThemeSmartEquipment(models.AbstractModel):
    _inherit = 'theme.utils'

    def _theme_smart_equipment_post_copy(self, mod):
        # Minimal theme activation hook (no CMS snippets required for portal-only theme).
        pass
