/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { STATE_CHIP_PREFIX, STAGE_CHIP_PREFIX } from "../troc_utils";

export class TrocStatusChip extends Component {
    static template = "theme_smart_equipment.TrocStatusChip";
    static props = {
        label: String,
        variant: { type: String, optional: true }, // equipment state or rma stage key
        kind: { type: String, optional: true }, // "state" | "stage"
    };

    get chipClass() {
        const prefix = this.props.kind === "stage" ? STAGE_CHIP_PREFIX : STATE_CHIP_PREFIX;
        const variant = this.props.variant || "secondary";
        return `o_tse_status_chip ${prefix}${variant}`;
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.troc_status_chip",
    TrocStatusChip
);
