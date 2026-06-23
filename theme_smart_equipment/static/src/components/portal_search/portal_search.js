/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { trocCall } from "../troc_utils";
import { TrocLoading } from "../troc_loading/troc_loading";

export class PortalSearch extends Component {
    static template = "theme_smart_equipment.PortalSearch";
    static components = { TrocLoading };
    static props = {
        onSelectEquipment: Function,
        onSelectRma: Function,
    };

    setup() {
        this.state = useState({ query: "", results: null, loading: false, open: false });
        this._debounce = null;
    }

    get placeholder() {
        return _t("Search serials or RMAs...");
    }

    get noResultsLabel() {
        return _t("No results");
    }

    onInput(ev) {
        this.state.query = ev.target.value;
        this.state.open = true;
        clearTimeout(this._debounce);
        if (this.state.query.length < 2) {
            this.state.results = null;
            return;
        }
        this._debounce = setTimeout(() => this.search(), 300);
    }

    async search() {
        this.state.loading = true;
        try {
            this.state.results = await trocCall(
                "helpdesk.ticket",
                "portal_search",
                [],
                { query: this.state.query, limit: 10 }
            );
        } finally {
            this.state.loading = false;
        }
    }

    selectEquipment(item) {
        this.state.open = false;
        this.state.query = "";
        this.props.onSelectEquipment(item.id);
    }

    selectRma(item) {
        this.state.open = false;
        this.state.query = "";
        this.props.onSelectRma(item.id);
    }

    close() {
        this.state.open = false;
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.portal_search",
    PortalSearch
);
