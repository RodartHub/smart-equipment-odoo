/** @odoo-module **/

import { Component, onMounted, onWillDestroy, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { isTrocOffline } from "../troc_utils";

export class OfflineBanner extends Component {
    static template = "theme_smart_equipment.OfflineBanner";
    static props = ["*"];

    setup() {
        this.state = useState({ offline: isTrocOffline() });
        this._onOfflineChange = (ev) => {
            this.state.offline = ev.detail.offline;
        };
        onMounted(() => {
            window.addEventListener("troc-offline-change", this._onOfflineChange);
        });
        onWillDestroy(() => {
            window.removeEventListener("troc-offline-change", this._onOfflineChange);
        });
    }

    get message() {
        return _t("No connection. Check your network and try again.");
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.offline_banner",
    OfflineBanner
);
