// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

.pragma library

function normalizeText(value) {
    if (value === null || value === undefined) {
        return "";
    }
    if (typeof value !== "string") {
        value = String(value);
    }
    return value.replace(/\s+/g, " ").trim();
}

function prettifyAppId(appId) {
    var id = normalizeText(appId);
    if (id.length === 0) {
        return "";
    }
    var slash = Math.max(id.lastIndexOf("/"), id.lastIndexOf("\\"));
    if (slash >= 0 && slash < id.length - 1) {
        id = id.slice(slash + 1);
    }
    var dot = id.lastIndexOf(".");
    if (dot >= 0 && dot < id.length - 1) {
        id = id.slice(dot + 1);
    }
    id = id.replace(/[._-]+/g, " ").trim();
    if (id.length === 0) {
        return "";
    }
    return id.split(" ").map(function(part) {
        if (part.length === 0) {
            return "";
        }
        return part.charAt(0).toUpperCase() + part.slice(1);
    }).join(" ");
}

function resolveDisplay(appName, genericName, appId, windowTitle, fallbackName) {
    var app = normalizeText(appName);
    var generic = normalizeText(genericName);
    var idName = prettifyAppId(appId);
    var title = normalizeText(windowTitle);
    var fallback = normalizeText(fallbackName);
    var identity = app || generic || idName;
    var primary = identity || title || fallback;
    var secondary = "";
    if (identity.length > 0 && title.length > 0
            && title.toLocaleLowerCase() !== identity.toLocaleLowerCase()) {
        secondary = title;
    }
    return {
        primary: primary,
        secondary: secondary,
        accessibleText: secondary.length > 0 ? primary + " — " + secondary : primary
    };
}
