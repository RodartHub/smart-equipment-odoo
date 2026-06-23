/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { getStageLabel, getStateLabel, trocCall } from "../troc_utils";
import { TrocStatusChip } from "../troc_status_chip/troc_status_chip";
import { TrocCard } from "../troc_card/troc_card";
import { TrocLoading } from "../troc_loading/troc_loading";

export class EquipmentDetail extends Component {
    static template = "theme_smart_equipment.EquipmentDetail";
    static components = { TrocStatusChip, TrocCard, TrocLoading };
    static props = {
        lotId: Number,
        onBack: Function,
        onOpenRma: { type: Function, optional: true },
    };

    setup() {
        this.state = useState({ data: null, loading: true });
        onWillStart(() => this.load());
    }

    get backLabel() {
        return _t("Back");
    }

    get historyTitle() {
        return _t("RMA History");
    }

    async load() {
        this.state.loading = true;
        try {
            this.state.data = await trocCall(
                "stock.lot",
                "portal_get_equipment_detail",
                [[this.props.lotId]]
            );
        } finally {
            this.state.loading = false;
        }
    }

    stateLabel(data) {
        return getStateLabel(data.state, data.state_label);
    }

    stageLabel(ticket) {
        return getStageLabel(ticket.stage, ticket.stage_label);
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.equipment_detail",
    EquipmentDetail
);
