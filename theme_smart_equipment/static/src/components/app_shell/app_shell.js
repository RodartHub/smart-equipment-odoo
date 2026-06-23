/** @odoo-module **/

import { Component, onMounted, onWillDestroy, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { applyColorSchemeFromCookie } from "../../hooks/use_color_scheme";
import {
    readPortalUrlState,
    tabsForRole,
    writePortalUrlState,
} from "../../hooks/use_portal_nav";
import { trocCall } from "../troc_utils";
import { PortalNav } from "../portal_nav/portal_nav";
import { UserMenu } from "../user_menu/user_menu";
import { PortalSearch } from "../portal_search/portal_search";
import { OfflineBanner } from "../offline_banner/offline_banner";
import { AmbassadorApp } from "../ambassador_app/ambassador_app";
import { SupportApp } from "../support_app/support_app";
import { TrocLoading } from "../troc_loading/troc_loading";

export class AppShell extends Component {
    static template = "theme_smart_equipment.AppShell";
    static components = {
        PortalNav,
        UserMenu,
        PortalSearch,
        OfflineBanner,
        AmbassadorApp,
        SupportApp,
        TrocLoading,
    };
    static props = {
        languages: { type: Array, optional: true },
        currentLang: { type: String, optional: true },
        initialRole: { type: String, optional: true },
        initialStore: { type: Object, optional: true },
        initialStores: { type: Array, optional: true },
        initialTab: { type: String, optional: true },
    };

    setup() {
        this.notification = useService("notification");
        const urlState = readPortalUrlState(
            this.props.initialRole || "none",
            this.props.initialTab
        );
        this.state = useState({
            loading: !this.props.initialRole,
            role: this.props.initialRole || null,
            store: this.props.initialStore || null,
            stores: this.props.initialStores || [],
            userName: "",
            lang: this.props.currentLang || "",
            activeTab: urlState.tab,
            detail: urlState.detail,
            badges: { open: 0, queue: 0, my_cases: 0 },
            queueFilter: null,
            switchingStore: false,
        });
        this._lastOpenCount = null;
        this._onRefresh = () => this.loadBadges();
        onMounted(() => {
            applyColorSchemeFromCookie();
            this.loadBadges();
            window.addEventListener("troc-rma-refresh", this._onRefresh);
            document.addEventListener("visibilitychange", this._onVisibility);
            this._registerServiceWorker();
        });
        onWillDestroy(() => {
            window.removeEventListener("troc-rma-refresh", this._onRefresh);
            document.removeEventListener("visibilitychange", this._onVisibility);
        });
        onWillStart(async () => {
            const needsContext = !this.props.initialRole
                || (this.props.initialRole === "ambassador" && !this.state.stores.length);
            if (needsContext) {
                await this.loadContext();
            }
        });
    }

    _onVisibility = async () => {
        if (document.visibilityState !== "visible") {
            return;
        }
        const prev = this._lastOpenCount;
        await this.loadBadges();
        if (prev !== null && this.state.badges.open > prev) {
            this.notification.add(_t("New RMA activity in queue."), { type: "info" });
        }
    };

    async _registerServiceWorker() {
        if ("serviceWorker" in navigator) {
            try {
                await navigator.serviceWorker.register("/my/troc/sw.js", { scope: "/my/troc/" });
            } catch (_e) {
                // PWA optional
            }
        }
    }

    get appTitle() {
        return _t("Smart Equipment");
    }

    get storeLabel() {
        if (!this.state.store) {
            return "";
        }
        return _t("Store #%s", this.state.store.number);
    }

    get hasMultipleStores() {
        return this.state.stores.length > 1;
    }

    get isAmbassador() {
        return this.state.role === "ambassador";
    }

    get isSupport() {
        return this.state.role === "support" || this.state.role === "manager";
    }

    get accessDeniedMessage() {
        return _t("Access denied.");
    }

    get navTabs() {
        return tabsForRole(this.state.role);
    }

    async loadContext() {
        this.state.loading = true;
        try {
            const ctx = await trocCall("res.users", "portal_get_user_context");
            this.state.role = ctx.role;
            this.state.stores = ctx.stores || [];
            this.state.store = ctx.active_store || ctx.store || null;
            this.state.userName = ctx.user_name || "";
            this.state.lang = ctx.lang || "";
            if (ctx.role === "none") {
                window.location.href = "/my";
                return;
            }
            const urlState = readPortalUrlState(ctx.role, this.props.initialTab);
            this.state.activeTab = urlState.tab;
            this.state.detail = urlState.detail;
        } finally {
            this.state.loading = false;
        }
    }

    async loadBadges() {
        try {
            const counts = await trocCall("helpdesk.ticket", "portal_get_rma_counts");
            this._lastOpenCount = this.state.badges.open;
            this.state.badges = counts;
            if (this._lastOpenCount === null) {
                this._lastOpenCount = counts.open;
            }
        } catch (_e) {
            // ignore badge errors
        }
    }

    selectTab(tab) {
        this.state.activeTab = tab;
        this.state.detail = null;
        writePortalUrlState({ tab, detail: null });
    }

    openEquipmentDetail(id) {
        this.state.activeTab = "equipment";
        this.state.detail = { type: "equipment", id };
        writePortalUrlState({ tab: "equipment", detail: this.state.detail });
    }

    openRmaDetail(id) {
        const tab = this.isAmbassador ? "rmas" : "queue";
        this.state.activeTab = tab;
        this.state.detail = { type: "rma", id };
        writePortalUrlState({ tab, detail: this.state.detail });
    }

    backFromDetail() {
        this.state.detail = null;
        writePortalUrlState({ tab: this.state.activeTab, detail: null });
    }

    navigateFromHome(tab, filter) {
        this.state.activeTab = tab;
        this.state.detail = null;
        this.state.queueFilter = filter || null;
        writePortalUrlState({ tab, detail: null });
    }

    async onRmaAction() {
        await this.loadBadges();
        window.dispatchEvent(new CustomEvent("troc-rma-refresh"));
    }

    onStoreChange(ev) {
        const storeId = Number.parseInt(ev.target.value, 10);
        if (Number.isNaN(storeId)) {
            return;
        }
        this.switchStore(storeId);
    }

    async switchStore(storeId) {
        if (this.state.switchingStore || this.state.store?.id === storeId) {
            return;
        }
        this.state.switchingStore = true;
        try {
            const ctx = await trocCall("res.users", "portal_set_active_store", [], {
                store_id: storeId,
            });
            this.state.stores = ctx.stores || [];
            this.state.store = ctx.active_store || ctx.store || null;
            this.state.detail = null;
            await this.loadBadges();
            window.dispatchEvent(new CustomEvent("troc-rma-refresh"));
        } catch (e) {
            this.notification.add(
                e.data?.message || e.message || _t("Could not switch store."),
                { type: "danger" }
            );
        } finally {
            this.state.switchingStore = false;
        }
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.app_shell",
    AppShell
);
