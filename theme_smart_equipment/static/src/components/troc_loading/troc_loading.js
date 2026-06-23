/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";

export class TrocLoading extends Component {
    static template = "theme_smart_equipment.TrocLoading";
    static props = {
        message: { type: String, optional: true },
        skeleton: { type: Boolean, optional: true },
    };

    get loadingMessage() {
        return this.props.message || _t("Loading...");
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.troc_loading",
    TrocLoading
);
