/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";

export class TrocCard extends Component {
    static template = "theme_smart_equipment.TrocCard";
    static props = {
        title: { type: String, optional: true },
        slots: { type: Object, optional: true },
    };
}

registry.category("public_components").add(
    "theme_smart_equipment.troc_card",
    TrocCard
);
