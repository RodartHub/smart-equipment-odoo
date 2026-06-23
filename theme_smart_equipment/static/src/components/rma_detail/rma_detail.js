/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { getFailureLabel, getStageLabel, trocCall } from "../troc_utils";
import { TrocStatusChip } from "../troc_status_chip/troc_status_chip";
import { TrocCard } from "../troc_card/troc_card";
import { TrocLoading } from "../troc_loading/troc_loading";
import { TrocEmptyState } from "../troc_empty_state/troc_empty_state";
import { RmaActionPanel } from "../support_rma_board/support_rma_board";

export class RmaDetail extends Component {
    static template = "theme_smart_equipment.RmaDetail";
    static components = { TrocStatusChip, TrocCard, TrocLoading, TrocEmptyState, RmaActionPanel };
    static props = {
        ticketId: Number,
        role: String,
        onBack: Function,
        onAction: { type: Function, optional: true },
    };

    setup() {
        this.state = useState({ ticket: null, timeline: [], loading: true });
        onWillStart(() => this.load());
    }

    get backLabel() {
        return _t("Back");
    }

    get timelineTitle() {
        return _t("Activity");
    }

    get emptyTimelineTitle() {
        return _t("No activity");
    }

    get emptyTimelineMessage() {
        return _t("No activity recorded yet.");
    }

    get serialLabel() {
        return _t("Serial:");
    }

    get storeLabel() {
        return _t("Store:");
    }

    get failureLabelText() {
        return _t("Failure:");
    }

    get isSupport() {
        return this.props.role === "support" || this.props.role === "manager";
    }

    async load() {
        this.state.loading = true;
        try {
            this.state.ticket = await trocCall(
                "helpdesk.ticket",
                "portal_get_rma_detail",
                [],
                { ticket_id: this.props.ticketId }
            );
            this.state.timeline = await trocCall(
                "helpdesk.ticket",
                "portal_get_rma_timeline",
                [],
                { ticket_id: this.props.ticketId }
            );
        } finally {
            this.state.loading = false;
        }
    }

    stageLabel(ticket) {
        return getStageLabel(ticket.stage, ticket.stage_label);
    }

    failureLabel(ticket) {
        return getFailureLabel(ticket.failure_type, ticket.failure_type_label);
    }

    async onPanelAction() {
        await this.load();
        if (this.props.onAction) {
            await this.props.onAction();
        }
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.rma_detail",
    RmaDetail
);
