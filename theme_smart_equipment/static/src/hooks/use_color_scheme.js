/** @odoo-module **/

import { cookie } from "@web/core/browser/cookie";
import { useState, onMounted } from "@odoo/owl";

const COOKIE_NAME = "color_scheme";

export function getColorScheme() {
    return cookie.get(COOKIE_NAME) || "light";
}

export function setColorScheme(scheme) {
    const value = scheme === "dark" ? "dark" : "light";
    cookie.set(COOKIE_NAME, value, 365 * 24 * 60 * 60);
    document.documentElement.setAttribute("data-bs-theme", value);
    return value;
}

export function applyColorSchemeFromCookie() {
    setColorScheme(getColorScheme());
}

export function useColorScheme() {
    const state = useState({ scheme: getColorScheme() });
    onMounted(() => {
        applyColorSchemeFromCookie();
        state.scheme = getColorScheme();
    });

    function toggle() {
        const next = state.scheme === "dark" ? "light" : "dark";
        state.scheme = setColorScheme(next);
    }

    function setScheme(scheme) {
        state.scheme = setColorScheme(scheme);
    }

    return { state, toggle, setScheme };
}
