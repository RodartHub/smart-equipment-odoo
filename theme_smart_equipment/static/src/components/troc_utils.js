/** @odoo-module **/

import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";

let _offline = false;

export function isTrocOffline() {
    return _offline;
}

export function setTrocOffline(value) {
    const changed = _offline !== value;
    _offline = value;
    if (changed) {
        window.dispatchEvent(new CustomEvent("troc-offline-change", { detail: { offline: value } }));
    }
}

export async function trocCall(model, method, args = [], kwargs = {}) {
    try {
        const result = await rpc(`/web/dataset/call_kw/${model}/${method}`, {
            model,
            method,
            args,
            kwargs,
        });
        setTrocOffline(false);
        return result;
    } catch (error) {
        if (!error.data && (error.message === "NetworkError" || error.name === "ConnectionLostError")) {
            setTrocOffline(true);
        }
        throw error;
    }
}

const STAGE_LABELS = {
    new: () => _t("New"),
    approved: () => _t("Approved"),
    in_transit: () => _t("In Transit"),
    received: () => _t("Received"),
    under_repair: () => _t("Under Repair"),
    ready: () => _t("Ready"),
    redeployed: () => _t("Redeployed"),
    closed: () => _t("Closed"),
};

const STATE_LABELS = {
    in_warehouse: () => _t("In Warehouse"),
    in_store: () => _t("In Store"),
    in_transit: () => _t("In Transit"),
    in_repair: () => _t("In Repair"),
    ready: () => _t("Ready for Redeploy"),
    decommissioned: () => _t("Decommissioned"),
};

const FAILURE_LABELS = {
    no_power: () => _t("No Power"),
    screen: () => _t("Screen Issue"),
    connectivity: () => _t("Connectivity"),
    other: () => _t("Other"),
};

export function getStageLabel(stage, stageLabel) {
    const labelFn = STAGE_LABELS[stage];
    return labelFn ? labelFn() : stageLabel || stage;
}

export function getStateLabel(state, stateLabel) {
    const labelFn = STATE_LABELS[state];
    return labelFn ? labelFn() : stateLabel || state;
}

export function getFailureLabel(failureType, failureTypeLabel) {
    const labelFn = FAILURE_LABELS[failureType];
    return labelFn ? labelFn() : failureTypeLabel || failureType;
}

export const STATE_CHIP_PREFIX = "o_tse_chip--state-";
export const STAGE_CHIP_PREFIX = "o_tse_chip--stage-";
