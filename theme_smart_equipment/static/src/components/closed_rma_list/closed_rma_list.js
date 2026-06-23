/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { getFailureLabel, getStageLabel, trocCall } from "../troc_utils";
import { TrocStatusChip } from "../troc_status_chip/troc_status_chip";
import { TrocEmptyState } from "../troc_empty_state/troc_empty_state";
import { TrocLoading } from "../troc_loading/troc_loading";
import { usePortalRefresh } from "../../hooks/use_portal_refresh";

export class ClosedRmaList extends Component {
    static template = "theme_smart_equipment.ClosedRmaList";
    static components = { TrocStatusChip, TrocEmptyState, TrocLoading };
    static props = {
        onSelect: { type: Function, optional: true },
    };

    setup() {
        this.state = useState({ tickets: [], loading: true });
        this.refresh = usePortalRefresh(() => this.load());
        onWillStart(() => this.load());
    }

    get sectionTitle() {
        return _t("Closed RMAs");
    }

    get emptyTitle() {
        return _t("No closed RMAs");
    }

    get emptyMessage() {
        return _t("Completed RMA requests will appear here.");
    }

    stageLabel(ticket) {
        return getStageLabel(ticket.stage, ticket.stage_label);
    }

    failureLabel(ticket) {
        return getFailureLabel(ticket.failure_type, ticket.failure_type_label);
    }

    async load() {
        this.state.loading = true;
        try {
            this.state.tickets = await trocCall(
                "helpdesk.ticket",
                "portal_get_closed_rmas",
                [],
                { limit: 50, offset: 0 }
            );
        } finally {
            this.state.loading = false;
        }
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.closed_rma_list",
    ClosedRmaList
);
