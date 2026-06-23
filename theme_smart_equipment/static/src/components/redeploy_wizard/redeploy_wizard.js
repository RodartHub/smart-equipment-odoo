/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { trocCall } from "../troc_utils";
import { TrocLoading } from "../troc_loading/troc_loading";

export class RedeployWizard extends Component {
    static template = "theme_smart_equipment.RedeployWizard";
    static components = { Dialog, TrocLoading };
    static props = {
        close: Function,
        ticketId: Number,
        programId: Number,
        onSubmitted: { type: Function, optional: true },
    };

    setup() {
        this.state = useState({
            stores: [],
            storeId: null,
            loading: true,
            submitting: false,
            error: "",
        });
        onWillStart(async () => {
            await this.loadStores();
        });
    }

    get dialogTitle() {
        return _t("Redeploy Equipment");
    }

    get targetStoreLabel() {
        return _t("Target Store");
    }

    get cancelLabel() {
        return _t("Cancel");
    }

    get confirmLabel() {
        return _t("Confirm Redeploy");
    }

    async loadStores() {
        try {
            this.state.stores = await trocCall(
                "troc.store",
                "portal_get_redeploy_targets",
                [],
                { program_id: this.props.programId }
            );
            if (this.state.stores.length) {
                this.state.storeId = this.state.stores[0].id;
            }
        } finally {
            this.state.loading = false;
        }
    }

    async submit() {
        if (!this.state.storeId) {
            this.state.error = _t("Select a target store.");
            return;
        }
        this.state.submitting = true;
        this.state.error = "";
        try {
            await trocCall(
                "helpdesk.ticket",
                "portal_action_redeploy",
                [[this.props.ticketId]],
                { store_id: this.state.storeId }
            );
            if (this.props.onSubmitted) {
                await this.props.onSubmitted();
            }
            this.props.close();
        } catch (e) {
            this.state.error = e.data?.message || e.message || _t("Redeploy failed.");
        } finally {
            this.state.submitting = false;
        }
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.redeploy_wizard",
    RedeployWizard
);
