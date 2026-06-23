/** @odoo-module **/

import { Component, onMounted, onWillDestroy, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { usePortalRefresh } from "../../hooks/use_portal_refresh";
import { getStageLabel, getStateLabel, trocCall } from "../troc_utils";
import { TrocStatusChip } from "../troc_status_chip/troc_status_chip";
import { TrocCard } from "../troc_card/troc_card";
import { TrocEmptyState } from "../troc_empty_state/troc_empty_state";
import { TrocLoading } from "../troc_loading/troc_loading";
import { RmaReportDialog } from "../rma_report_dialog/rma_report_dialog";

export class EquipmentDashboard extends Component {
    static template = "theme_smart_equipment.EquipmentDashboard";
    static components = { TrocStatusChip, TrocCard, TrocEmptyState, TrocLoading };
    static props = {
        onSelect: { type: Function, optional: true },
        onRmaRefresh: { type: Function, optional: true },
    };

    setup() {
        this.dialog = useService("dialog");
        this.notification = useService("notification");
        this.state = useState({ equipment: [], loading: true });
        this.refresh = usePortalRefresh(() => this.loadEquipment());
        this._onStoreRefresh = () => this.loadEquipment();
        onMounted(() => window.addEventListener("troc-rma-refresh", this._onStoreRefresh));
        onWillDestroy(() => window.removeEventListener("troc-rma-refresh", this._onStoreRefresh));
        onWillStart(async () => {
            await this.loadEquipment();
        });
    }

    get emptyTitle() {
        return _t("No equipment");
    }

    get emptyMessage() {
        return _t("No equipment assigned to your store.");
    }

    get reportIssueLabel() {
        return _t("Report Issue");
    }

    get openRmaLabel() {
        return _t("Open RMA:");
    }

    stateLabel(item) {
        return getStateLabel(item.state, item.state_label);
    }

    openRmaStageLabel(openRma) {
        return getStageLabel(openRma.stage, openRma.stage_label);
    }

    async loadEquipment() {
        this.state.loading = true;
        try {
            this.state.equipment = await trocCall("stock.lot", "portal_get_my_equipment");
        } finally {
            this.state.loading = false;
        }
    }

    openReportDialog(ev, equipment) {
        ev.stopPropagation();
        this.dialog.add(RmaReportDialog, {
            lotId: equipment.id,
            lotName: equipment.name,
            onSubmitted: async () => {
                await this.loadEquipment();
                window.dispatchEvent(new CustomEvent("troc-rma-refresh"));
                if (this.props.onRmaRefresh) {
                    await this.props.onRmaRefresh();
                }
                this.notification.add(_t("RMA submitted successfully."), { type: "success" });
            },
        });
    }

    selectEquipment(item) {
        if (this.props.onSelect) {
            this.props.onSelect(item.id);
        }
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.equipment_dashboard",
    EquipmentDashboard
);
