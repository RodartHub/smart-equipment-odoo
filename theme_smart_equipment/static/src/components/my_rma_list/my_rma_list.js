/** @odoo-module **/

import { Component, onMounted, onWillDestroy, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { usePortalRefresh } from "../../hooks/use_portal_refresh";
import { getFailureLabel, getStageLabel, trocCall } from "../troc_utils";
import { TrocStatusChip } from "../troc_status_chip/troc_status_chip";
import { TrocEmptyState } from "../troc_empty_state/troc_empty_state";
import { TrocLoading } from "../troc_loading/troc_loading";

export class MyRmaList extends Component {
    static template = "theme_smart_equipment.MyRmaList";
    static components = { TrocStatusChip, TrocEmptyState, TrocLoading };
    static props = {
        onSelect: { type: Function, optional: true },
        onRmaRefresh: { type: Function, optional: true },
    };

    setup() {
        this.state = useState({ tickets: [], loading: true });
        this.refresh = usePortalRefresh(() => this.loadRmas());
        this._onRefresh = () => this.loadRmas();
        onWillStart(() => this.loadRmas());
        onMounted(() => window.addEventListener("troc-rma-refresh", this._onRefresh));
        onWillDestroy(() => window.removeEventListener("troc-rma-refresh", this._onRefresh));
    }

    get sectionTitle() {
        return _t("My RMA Requests");
    }

    get emptyTitle() {
        return _t("No RMAs yet");
    }

    get emptyMessage() {
        return _t("No RMA requests yet.");
    }

    stageLabel(ticket) {
        return getStageLabel(ticket.stage, ticket.stage_label);
    }

    failureLabel(ticket) {
        return getFailureLabel(ticket.failure_type, ticket.failure_type_label);
    }

    async loadRmas() {
        this.state.loading = true;
        try {
            this.state.tickets = await trocCall("helpdesk.ticket", "portal_get_my_rmas");
        } finally {
            this.state.loading = false;
        }
    }

    selectTicket(ticket) {
        if (this.props.onSelect) {
            this.props.onSelect(ticket.id);
        }
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.my_rma_list",
    MyRmaList
);
