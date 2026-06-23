/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { getStageLabel } from "../troc_utils";
import { TrocStatusChip } from "../troc_status_chip/troc_status_chip";

const KANBAN_STAGES = [
    "new", "approved", "in_transit", "received", "under_repair", "ready", "redeployed",
];

export class SupportKanban extends Component {
    static template = "theme_smart_equipment.SupportKanban";
    static components = { TrocStatusChip };
    static props = {
        tickets: Array,
        onSelect: Function,
    };

    get kanbanStages() {
        return KANBAN_STAGES;
    }

    get storePrefix() {
        return _t("Store #");
    }

    stageLabel(stage) {
        return getStageLabel(stage, stage);
    }

    ticketsForStage(stage) {
        return this.props.tickets.filter((t) => t.stage === stage);
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.support_kanban",
    SupportKanban
);
