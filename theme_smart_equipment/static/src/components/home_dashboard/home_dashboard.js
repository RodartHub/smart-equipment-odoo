/** @odoo-module **/

import { Component, onMounted, onWillDestroy, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { getStageLabel, trocCall } from "../troc_utils";
import { TrocLoading } from "../troc_loading/troc_loading";

export class HomeDashboard extends Component {
    static template = "theme_smart_equipment.HomeDashboard";
    static components = { TrocLoading };
    static props = {
        role: String,
        onNavigate: Function,
    };

    setup() {
        this.state = useState({ stats: null, loading: true });
        this._onStoreRefresh = () => this.loadStats();
        onMounted(() => window.addEventListener("troc-rma-refresh", this._onStoreRefresh));
        onWillDestroy(() => window.removeEventListener("troc-rma-refresh", this._onStoreRefresh));
        onWillStart(() => this.loadStats());
    }

    get title() {
        return _t("Overview");
    }

    get equipmentLabel() {
        return _t("Equipment");
    }

    get openRmasLabel() {
        return _t("Open RMAs");
    }

    get inRepairLabel() {
        return _t("In Repair");
    }

    get queueTotalLabel() {
        return _t("Queue Total");
    }

    get oldestNewRmaLabel() {
        return _t("Oldest New RMA");
    }

    get hoursSuffix() {
        return _t("h");
    }

    async loadStats() {
        this.state.loading = true;
        try {
            this.state.stats = await trocCall("helpdesk.ticket", "portal_get_dashboard_stats");
        } finally {
            this.state.loading = false;
        }
    }

    get stageEntries() {
        const byStage = this.state.stats?.by_stage || {};
        return Object.entries(byStage).map(([stage, count]) => ({
            stage,
            count,
            label: getStageLabel(stage, stage),
        }));
    }

    navigate(tab, filter) {
        this.props.onNavigate(tab, filter);
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.home_dashboard",
    HomeDashboard
);
