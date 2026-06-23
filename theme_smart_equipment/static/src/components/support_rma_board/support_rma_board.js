/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { usePortalRefresh } from "../../hooks/use_portal_refresh";
import { getFailureLabel, getStageLabel, trocCall } from "../troc_utils";
import { TrocStatusChip } from "../troc_status_chip/troc_status_chip";
import { TrocEmptyState } from "../troc_empty_state/troc_empty_state";
import { TrocLoading } from "../troc_loading/troc_loading";
import { SupportKanban } from "../support_kanban/support_kanban";
import { RedeployWizard } from "../redeploy_wizard/redeploy_wizard";
import { ConfirmDialog } from "../confirm_dialog/confirm_dialog";

const VIEW_KEY = "troc_support_queue_view";

export class RmaActionPanel extends Component {
    static template = "theme_smart_equipment.RmaActionPanel";
    static props = {
        ticket: Object,
        onAction: Function,
        showClaim: { type: Boolean, optional: true },
    };

    setup() {
        this.notification = useService("notification");
        this.dialog = useService("dialog");
        this.state = useState({ loading: false });
    }

    get stage() {
        return this.props.ticket.stage;
    }

    get approveLabel() {
        return _t("Approve");
    }

    get markReceivedLabel() {
        return _t("Mark Received");
    }

    get startRepairLabel() {
        return _t("Start Repair");
    }

    get markReadyLabel() {
        return _t("Mark Ready");
    }

    get redeployLabel() {
        return _t("Redeploy");
    }

    get closeLabel() {
        return _t("Close");
    }

    get claimLabel() {
        return _t("Claim");
    }

    get canAct() {
        return this.props.ticket.can_act !== false;
    }

    get canClaim() {
        return this.props.showClaim && this.props.ticket.can_claim;
    }

    async runAction(method, kwargs = {}) {
        this.state.loading = true;
        try {
            const result = await trocCall(
                "helpdesk.ticket",
                method,
                [[this.props.ticket.id]],
                kwargs
            );
            await this.props.onAction(result);
            this.notification.add(_t("Action completed."), { type: "success" });
        } catch (e) {
            this.notification.add(
                e.data?.message || e.message || _t("Action failed."),
                { type: "danger" }
            );
        } finally {
            this.state.loading = false;
        }
    }

    confirmAndRun(method, title, message) {
        this.dialog.add(ConfirmDialog, {
            title,
            message,
            onConfirm: () => this.runAction(method),
        });
    }

    onApprove() {
        this.confirmAndRun(
            "portal_action_approve",
            _t("Approve RMA"),
            _t("Approve this RMA and create the return picking?")
        );
    }

    onClose() {
        this.confirmAndRun(
            "portal_action_close",
            _t("Close RMA"),
            _t("Close this RMA ticket? This cannot be undone.")
        );
    }

    openRedeploy() {
        this.dialog.add(RedeployWizard, {
            ticketId: this.props.ticket.id,
            programId: this.props.ticket.program_id,
            onSubmitted: () => this.props.onAction({}),
        });
    }

    onClaim() {
        this.runAction("portal_action_claim");
    }
}

export class SupportRmaBoard extends Component {
    static template = "theme_smart_equipment.SupportRmaBoard";
    static components = {
        SupportKanban,
        TrocStatusChip,
        TrocEmptyState,
        TrocLoading,
    };
    static props = {
        mode: { type: String, optional: true },
        initialFilter: { type: Object, optional: true },
        onSelect: { type: Function, optional: true },
        onAction: { type: Function, optional: true },
    };

    setup() {
        this.state = useState({
            tickets: [],
            loading: true,
            filters: {
                stage: this.props.initialFilter?.stage || "",
                failure_type: "",
                q: "",
            },
            view: localStorage.getItem(VIEW_KEY) || "list",
        });
        this.refresh = usePortalRefresh(() => this.loadQueue());
        onWillStart(() => this.loadQueue());
    }

    get isMyCases() {
        return this.props.mode === "my_cases";
    }

    get emptyTitle() {
        return this.isMyCases ? _t("No assigned cases") : _t("Queue empty");
    }

    get emptyMessage() {
        if (this.hasActiveFilters) {
            return _t("No tickets match your filters.");
        }
        return this.isMyCases
            ? _t("You have no open cases assigned to you.")
            : _t("No open RMA tickets.");
    }

    get availableLabel() {
        return _t("Available");
    }

    get myCaseLabel() {
        return _t("My Case");
    }

    get claimLabel() {
        return _t("Claim");
    }

    get clearFiltersLabel() {
        return _t("Clear filters");
    }

    get listViewLabel() {
        return _t("List");
    }

    get kanbanViewLabel() {
        return _t("Kanban");
    }

    get searchPlaceholder() {
        return _t("Search serial...");
    }

    get allStagesLabel() {
        return _t("All stages");
    }

    get allFailuresLabel() {
        return _t("All failures");
    }

    get stageFilterOptions() {
        return [
            { value: "", label: this.allStagesLabel },
            { value: "new", label: getStageLabel("new", "new") },
            { value: "approved", label: getStageLabel("approved", "approved") },
            { value: "received", label: getStageLabel("received", "received") },
            { value: "under_repair", label: getStageLabel("under_repair", "under_repair") },
            { value: "ready", label: getStageLabel("ready", "ready") },
            { value: "redeployed", label: getStageLabel("redeployed", "redeployed") },
        ];
    }

    get failureFilterOptions() {
        return [
            { value: "", label: this.allFailuresLabel },
            { value: "no_power", label: getFailureLabel("no_power", "no_power") },
            { value: "screen", label: getFailureLabel("screen", "screen") },
            { value: "connectivity", label: getFailureLabel("connectivity", "connectivity") },
            { value: "other", label: getFailureLabel("other", "other") },
        ];
    }

    get hasActiveFilters() {
        const f = this.state.filters;
        return !!(f.stage || f.failure_type || f.q);
    }

    get emptyIcon() {
        return this.hasActiveFilters ? "🔍" : "📥";
    }

    stageLabel(ticket) {
        return getStageLabel(ticket.stage, ticket.stage_label);
    }

    failureTypeLabel(ticket) {
        return getFailureLabel(ticket.failure_type, ticket.failure_type_label);
    }

    async loadQueue() {
        this.state.loading = true;
        try {
            const filters = {};
            if (this.state.filters.stage) {
                filters.stage = this.state.filters.stage;
            }
            if (this.state.filters.failure_type) {
                filters.failure_type = this.state.filters.failure_type;
            }
            if (this.state.filters.q) {
                filters.q = this.state.filters.q;
            }
            const method = this.isMyCases
                ? "portal_get_my_assigned_rmas"
                : "portal_get_support_queue";
            this.state.tickets = await trocCall("helpdesk.ticket", method, [], { filters });
        } finally {
            this.state.loading = false;
        }
    }

    async claimTicket(ev, ticket) {
        ev.stopPropagation();
        try {
            await trocCall("helpdesk.ticket", "portal_action_claim", [[ticket.id]]);
            await this.loadQueue();
            if (this.props.onAction) {
                await this.props.onAction({});
            }
        } catch (e) {
            // parent may show notification via detail view; board stays silent on claim errors
            console.error(e);
        }
    }

    assignmentLabel(ticket) {
        if (ticket.is_unassigned) {
            return this.availableLabel;
        }
        if (ticket.is_mine) {
            return this.myCaseLabel;
        }
        return ticket.assigned_user_name || "";
    }

    setView(view) {
        this.state.view = view;
        localStorage.setItem(VIEW_KEY, view);
    }

    clearFilters() {
        this.state.filters = { stage: "", failure_type: "", q: "" };
        this.loadQueue();
    }

    onFilterChange(field, ev) {
        this.state.filters[field] = ev.target.value;
        this.loadQueue();
    }

    selectTicket(ticket) {
        if (this.props.onSelect) {
            this.props.onSelect(ticket.id);
        }
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.support_rma_board",
    SupportRmaBoard
);

registry.category("public_components").add(
    "theme_smart_equipment.rma_action_panel",
    RmaActionPanel
);
