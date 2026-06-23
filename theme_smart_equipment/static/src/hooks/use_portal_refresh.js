/** @odoo-module **/

import { onMounted, onWillDestroy, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";

const PULL_THRESHOLD = 70;

export function usePortalRefresh(onRefresh) {
    const state = useState({ refreshing: false, pullDistance: 0 });
    let touchStartY = 0;
    let containerEl = null;

    async function refresh() {
        if (state.refreshing) {
            return;
        }
        state.refreshing = true;
        try {
            await onRefresh();
        } finally {
            state.refreshing = false;
            state.pullDistance = 0;
        }
    }

    function onTouchStart(ev) {
        if (!containerEl || containerEl.scrollTop > 0) {
            return;
        }
        touchStartY = ev.touches[0].clientY;
    }

    function onTouchMove(ev) {
        if (!containerEl || containerEl.scrollTop > 0 || !touchStartY) {
            return;
        }
        const delta = ev.touches[0].clientY - touchStartY;
        if (delta > 0) {
            state.pullDistance = Math.min(delta, PULL_THRESHOLD * 1.5);
        }
    }

    async function onTouchEnd() {
        if (state.pullDistance >= PULL_THRESHOLD) {
            await refresh();
        } else {
            state.pullDistance = 0;
        }
        touchStartY = 0;
    }

    onMounted(() => {
        containerEl = document.querySelector(".o_tse_main");
        if (containerEl) {
            containerEl.addEventListener("touchstart", onTouchStart, { passive: true });
            containerEl.addEventListener("touchmove", onTouchMove, { passive: true });
            containerEl.addEventListener("touchend", onTouchEnd);
        }
    });

    onWillDestroy(() => {
        if (containerEl) {
            containerEl.removeEventListener("touchstart", onTouchStart);
            containerEl.removeEventListener("touchmove", onTouchMove);
            containerEl.removeEventListener("touchend", onTouchEnd);
        }
    });

    return {
        state,
        refresh,
        pullLabel: _t("Pull to refresh"),
        refreshLabel: _t("Refresh"),
    };
}
