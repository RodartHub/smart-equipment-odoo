/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";

export class TrocEmptyState extends Component {
    static template = "theme_smart_equipment.TrocEmptyState";
    static props = {
        title: String,
        message: { type: String, optional: true },
        icon: { type: String, optional: true },
    };
}

registry.category("public_components").add(
    "theme_smart_equipment.troc_empty_state",
    TrocEmptyState
);
