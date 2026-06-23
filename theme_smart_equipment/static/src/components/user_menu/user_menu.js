/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useColorScheme } from "../../hooks/use_color_scheme";

export class UserMenu extends Component {
    static template = "theme_smart_equipment.UserMenu";
    static props = {
        userName: { type: String, optional: true },
        languages: { type: Array, optional: true },
        currentLang: { type: String, optional: true },
    };

    setup() {
        this.colorScheme = useColorScheme();
        this.state = useState({ open: false });
    }

    get initials() {
        const name = this.props.userName || "";
        const parts = name.trim().split(/\s+/);
        if (!parts.length) {
            return "?";
        }
        if (parts.length === 1) {
            return parts[0].slice(0, 2).toUpperCase();
        }
        return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
    }

    get logoutUrl() {
        const redirect = encodeURIComponent("/web/login?redirect=/my/troc/app");
        return `/web/session/logout?redirect=${redirect}`;
    }

    get securityUrl() {
        return "/my/security";
    }

    get darkModeLabel() {
        return this.colorScheme.state.scheme === "dark" ? _t("Light mode") : _t("Dark mode");
    }

    get languageLabel() {
        return _t("Language");
    }

    get logoutLabel() {
        return _t("Log out");
    }

    get securityLabel() {
        return _t("Password & Security");
    }

    toggleMenu() {
        this.state.open = !this.state.open;
    }

    closeMenu() {
        this.state.open = false;
    }

    _stripLangPrefix(path) {
        const languages = this.props.languages || [];
        for (const lang of languages) {
            const prefix = `/${lang[1]}`;
            if (path === prefix) {
                return "/";
            }
            if (path.startsWith(`${prefix}/`)) {
                return path.slice(prefix.length) || "/";
            }
        }
        return path;
    }

    _getReturnUrl(selectEl) {
        const option = selectEl.options[selectEl.selectedIndex];
        if (option?.dataset.returnUrl) {
            return option.dataset.returnUrl;
        }
        const neutral = this._stripLangPrefix(window.location.pathname);
        return neutral + window.location.search;
    }

    onLangChange(ev) {
        const select = ev.target;
        const urlCode = select.value;
        if (!urlCode) {
            return;
        }
        const redirect = {
            lang: encodeURIComponent(urlCode),
            url: encodeURIComponent(this._getReturnUrl(select)),
            hash: encodeURIComponent(window.location.hash || ""),
        };
        window.location.href = `/website/lang/${redirect.lang}?r=${redirect.url}${redirect.hash}`;
    }

    toggleColorScheme() {
        this.colorScheme.toggle();
    }
}

registry.category("public_components").add(
    "theme_smart_equipment.user_menu",
    UserMenu
);
