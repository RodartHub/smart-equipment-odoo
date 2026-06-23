/** @odoo-module **/

import { Component } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";

export class ConfirmDialog extends Component {
    static template = "theme_smart_equipment.ConfirmDialog";
    static components = { Dialog };
    static props = {
        close: Function,
        title: String,
        message: String,
        confirmLabel: { type: String, optional: true },
        onConfirm: Function,
    };

    get cancelLabel() {
        return _t("Cancel");
    }

    get confirmText() {
        return this.props.confirmLabel || _t("Confirm");
    }

    async confirm() {
        await this.props.onConfirm();
        this.props.close();
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.confirm_dialog",
    ConfirmDialog
);
