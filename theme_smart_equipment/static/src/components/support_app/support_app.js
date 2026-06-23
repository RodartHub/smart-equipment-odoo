/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { HomeDashboard } from "../home_dashboard/home_dashboard";
import { SupportRmaBoard } from "../support_rma_board/support_rma_board";
import { RmaDetail } from "../rma_detail/rma_detail";
import { ClosedRmaList } from "../closed_rma_list/closed_rma_list";

export class SupportApp extends Component {
    static template = "theme_smart_equipment.SupportApp";
    static components = { HomeDashboard, SupportRmaBoard, RmaDetail, ClosedRmaList };
    static props = {
        activeTab: String,
        detail: { type: Object, optional: true },
        role: String,
        queueFilter: { type: Object, optional: true },
        onOpenRma: Function,
        onBack: Function,
        onNavigate: Function,
        onRmaAction: Function,
    };
}

registry.category("public_components").add(
    "theme_smart_equipment.support_app",
    SupportApp
);
