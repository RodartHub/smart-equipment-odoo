/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { trocCall } from "../troc_utils";

export class RmaReportDialog extends Component {
    static template = "theme_smart_equipment.RmaReportDialog";
    static components = { Dialog };
    static props = {
        close: Function,
        lotId: Number,
        lotName: String,
        onSubmitted: { type: Function, optional: true },
    };

    setup() {
        this.state = useState({
            failureType: "no_power",
            description: "",
            submitting: false,
            error: "",
        });
    }

    get dialogTitle() {
        return _t("Report Issue — %s", this.props.lotName);
    }

    get failureTypeLabel() {
        return _t("Failure Type");
    }

    get descriptionLabel() {
        return _t("Description");
    }

    get descriptionPlaceholder() {
        return _t("Describe the issue...");
    }

    get cancelLabel() {
        return _t("Cancel");
    }

    get submitLabel() {
        return _t("Submit RMA");
    }

    get failureTypeOptions() {
        return [
            { value: "no_power", label: _t("No Power") },
            { value: "screen", label: _t("Screen Issue") },
            { value: "connectivity", label: _t("Connectivity") },
            { value: "other", label: _t("Other") },
        ];
    }

    async submit() {
        this.state.submitting = true;
        this.state.error = "";
        try {
            await trocCall("helpdesk.ticket", "portal_create_rma", [], {
                lot_id: this.props.lotId,
                failure_type: this.state.failureType,
                description: this.state.description,
            });
            if (this.props.onSubmitted) {
                await this.props.onSubmitted();
            }
            this.props.close();
        } catch (e) {
            this.state.error = e.data?.message || e.message || _t("Failed to create RMA.");
        } finally {
            this.state.submitting = false;
        }
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.rma_report_dialog",
    RmaReportDialog
);
