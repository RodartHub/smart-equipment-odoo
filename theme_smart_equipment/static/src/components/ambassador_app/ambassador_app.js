/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { HomeDashboard } from "../home_dashboard/home_dashboard";
import { EquipmentDashboard } from "../equipment_dashboard/equipment_dashboard";
import { EquipmentDetail } from "../equipment_detail/equipment_detail";
import { MyRmaList } from "../my_rma_list/my_rma_list";
import { RmaDetail } from "../rma_detail/rma_detail";
export class AmbassadorApp extends Component {
    static template = "theme_smart_equipment.AmbassadorApp";
    static components = {
        HomeDashboard,
        EquipmentDashboard,
        EquipmentDetail,
        MyRmaList,
        RmaDetail,
    };
    static props = {
        activeTab: String,
        detail: { type: Object, optional: true },
        role: String,
        onOpenEquipment: Function,
        onOpenRma: Function,
        onBack: Function,
        onNavigate: Function,
        onRmaRefresh: Function,
    };
}

registry.category("public_components").add(
    "theme_smart_equipment.ambassador_app",
    AmbassadorApp
);
