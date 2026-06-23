/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";

const TAB_LABELS = {
    home: () => _t("Home"),
    equipment: () => _t("Equipment"),
    rmas: () => _t("RMAs"),
    queue: () => _t("Queue"),
    my_cases: () => _t("My Cases"),
    history: () => _t("History"),
};

const TAB_ICONS = {
    home: "fa-home",
    equipment: "fa-cube",
    rmas: "fa-list-alt",
    queue: "fa-inbox",
    my_cases: "fa-user",
    history: "fa-history",
};

export class PortalNav extends Component {
    static template = "theme_smart_equipment.PortalNav";
    static props = {
        tabs: Array,
        activeTab: String,
        badges: { type: Object, optional: true },
        onTabSelect: Function,
    };

    tabLabel(tab) {
        const fn = TAB_LABELS[tab];
        return fn ? fn() : tab;
    }

    tabIcon(tab) {
        return TAB_ICONS[tab] || "fa-circle";
    }

    badgeCount(tab) {
        const badges = this.props.badges || {};
        if (tab === "rmas") {
            return badges.open > 0 ? badges.open : null;
        }
        if (tab === "queue") {
            const count = badges.queue ?? badges.open;
            return count > 0 ? count : null;
        }
        if (tab === "my_cases") {
            return badges.my_cases > 0 ? badges.my_cases : null;
        }
        return null;
    }

    tabClass(tab) {
        const active = this.props.activeTab === tab;
        return `o_tse_nav_item${active ? " o_tse_nav_item--active" : ""}`;
    }

    selectTab(tab) {
        this.props.onTabSelect(tab);
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.portal_nav",
    PortalNav
);
