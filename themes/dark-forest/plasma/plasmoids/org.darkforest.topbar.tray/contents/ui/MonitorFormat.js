// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

.pragma library

function clampPercent(value) {
    const n = Number(value);
    if (!Number.isFinite(n)) {
        return NaN;
    }
    return Math.max(0, Math.min(100, n));
}

function formatPercent(value) {
    const n = clampPercent(value);
    return Number.isNaN(n) ? "—" : Math.round(n) + "%";
}

function fraction(value) {
    const n = clampPercent(value);
    return Number.isNaN(n) ? 0 : n / 100;
}

function formatBytes(bytes) {
    const n = Number(bytes);
    if (!Number.isFinite(n) || n < 0) {
        return "—";
    }
    if (n < 1024) {
        return Math.round(n) + " B";
    }
    if (n < 1024 * 1024) {
        return Math.round(n / 1024) + " KiB";
    }
    if (n < 1024 * 1024 * 1024) {
        return (n / (1024 * 1024)).toFixed(1) + " MiB";
    }
    if (n < 1024 * 1024 * 1024 * 1024) {
        return (n / (1024 * 1024 * 1024)).toFixed(1) + " GiB";
    }
    return (n / (1024 * 1024 * 1024 * 1024)).toFixed(1) + " TiB";
}
