/** @odoo-module **/

const TAB_PARAM = "tab";
const RMA_PARAM = "rma";
const EQUIPMENT_PARAM = "equipment";

export const AMBASSADOR_TABS = ["home", "equipment", "rmas"];
export const SUPPORT_TABS = ["home", "queue", "my_cases", "history"];

export function getDefaultTab(role, initialTab) {
    if (initialTab) {
        return initialTab;
    }
    return role === "ambassador" ? "equipment" : "queue";
}

export function readPortalUrlState(role, initialTab) {
    const params = new URLSearchParams(window.location.search);
    const defaultTab = getDefaultTab(role, initialTab);
    const tab = params.get(TAB_PARAM) || defaultTab;
    const rmaId = params.get(RMA_PARAM);
    const equipmentId = params.get(EQUIPMENT_PARAM);
    let detail = null;
    if (rmaId) {
        detail = { type: "rma", id: parseInt(rmaId, 10) };
    } else if (equipmentId) {
        detail = { type: "equipment", id: parseInt(equipmentId, 10) };
    }
    return { tab, detail };
}

export function writePortalUrlState({ tab, detail }) {
    const url = new URL(window.location.href);
    if (tab) {
        url.searchParams.set(TAB_PARAM, tab);
    }
    url.searchParams.delete(RMA_PARAM);
    url.searchParams.delete(EQUIPMENT_PARAM);
    if (detail?.type === "rma" && detail.id) {
        url.searchParams.set(RMA_PARAM, String(detail.id));
    } else if (detail?.type === "equipment" && detail.id) {
        url.searchParams.set(EQUIPMENT_PARAM, String(detail.id));
    }
    window.history.replaceState({}, "", url);
}

export function tabsForRole(role) {
    if (role === "ambassador") {
        return AMBASSADOR_TABS;
    }
    if (role === "support" || role === "manager") {
        return SUPPORT_TABS;
    }
    return [];
}
