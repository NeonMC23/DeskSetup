// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick

import "WeatherApi.js" as WeatherApi

QtObject {
    id: source

    property bool active: false
    property string latitude: ""
    property string longitude: ""
    property string locationName: ""
    property string units: "metric"
    property string apiEndpoint: WeatherApi.defaultEndpoint
    property int refreshIntervalMs: 900000
    property int retryBaseMs: 60000
    property int requestTimeoutMs: 10000
    property int staleAfterMs: Math.max(1, refreshIntervalMs * 2)

    // Bounded in-memory cache: one current observation plus up to three daily
    // forecast rows. Nothing is written to disk, and failed refreshes never
    // present cached values as current observations.
    property var data: null
    property bool loading: false
    property bool stale: false
    property string lastError: ""
    property double lastSuccessMs: 0
    property double lastAttemptMs: 0
    property int consecutiveFailures: 0
    property int dataRevision: 0

    property int requestSerial: 0
    property var xhr: null
    property bool initialized: false
    property string appliedLocationKey: ""
    property bool locationActivationScheduled: false

    readonly property var locationInfo: WeatherApi.parseLocation(latitude, longitude)
    readonly property string locationKey: locationInfo.valid
        ? WeatherApi.formatCoordinate(locationInfo.latitude) + "," + WeatherApi.formatCoordinate(locationInfo.longitude)
        : ""
    readonly property bool configured: locationInfo.valid

    readonly property string state: {
        if (!configured) {
            return "unconfigured";
        }
        if (data !== null && !stale && lastSuccessMs > 0) {
            return "ready";
        }
        if (data !== null && stale) {
            return "stale";
        }
        if (loading) {
            return "loading";
        }
        if (lastError.length > 0) {
            return "error";
        }
        return active ? "loading" : "idle";
    }

    property Timer refreshTimer: Timer {
        interval: source.refreshIntervalMs
        repeat: false
        onTriggered: source.startRequest()
    }

    property Timer requestTimeoutTimer: Timer {
        interval: source.requestTimeoutMs
        repeat: false
        onTriggered: source.handleTimeout()
    }

    Component.onCompleted: {
        initialized = true;
        appliedLocationKey = locationKey;
        if (active) {
            activate();
        }
    }

    Component.onDestruction: {
        refreshTimer.stop();
        abortRequest();
    }

    onActiveChanged: {
        if (!initialized) {
            return;
        }
        if (active) {
            activate();
        } else {
            deactivate();
        }
    }

    onLocationKeyChanged: {
        if (!initialized || locationKey === appliedLocationKey) {
            return;
        }
        appliedLocationKey = locationKey;
        abortRequest();
        refreshTimer.stop();
        data = null;
        stale = false;
        lastSuccessMs = 0;
        lastError = "";
        consecutiveFailures = 0;
        loading = false;
        dataRevision += 1;
        if (active && locationIsConfigured()) {
            scheduleLocationActivation();
        }
    }

    onApiEndpointChanged: {
        if (!initialized || !active) {
            return;
        }
        if (locationKey === appliedLocationKey) {
            abortRequest();
            refreshTimer.stop();
            data = null;
            stale = false;
            lastSuccessMs = 0;
            lastError = "";
            consecutiveFailures = 0;
            dataRevision += 1;
            activate();
        }
    }

    function locationIsConfigured() {
        return WeatherApi.parseLocation(latitude, longitude).valid;
    }

    function scheduleLocationActivation() {
        if (locationActivationScheduled) {
            return;
        }
        locationActivationScheduled = true;
        Qt.callLater(function() {
            source.locationActivationScheduled = false;
            if (!source.active || !source.locationIsConfigured()) {
                return;
            }
            if (source.data === null && !source.loading) {
                source.activate();
            }
        });
    }

    function errorMessage(kind) {
        switch (kind) {
        case "timeout":
            return i18nc("@info:tooltip", "Weather request timed out");
        case "network":
            return i18nc("@info:tooltip", "Network unavailable");
        case "http":
            return i18nc("@info:tooltip", "Weather service returned an error");
        case "malformed":
            return i18nc("@info:tooltip", "Weather response could not be read");
        case "unconfigured":
            return i18nc("@info:tooltip", "Weather location not configured");
        default:
            return i18nc("@info:tooltip", "Weather unavailable");
        }
    }

    function activate() {
        if (!locationIsConfigured()) {
            abortRequest();
            refreshTimer.stop();
            return;
        }
        if (!active) {
            return;
        }
        var now = Date.now();
        if (data !== null) {
            var age = now - lastSuccessMs;
            if (stale || age > staleAfterMs) {
                stale = true;
                if (!loading) {
                    refreshTimer.stop();
                    startRequest();
                }
                return;
            }
            if (age >= refreshIntervalMs) {
                if (!loading) {
                    refreshTimer.stop();
                    startRequest();
                }
                return;
            }
            if (!loading) {
                scheduleNext(refreshIntervalMs - age);
            }
            return;
        }
        if (!loading) {
            startRequest();
        }
    }

    function deactivate() {
        refreshTimer.stop();
        abortRequest();
    }

    function refreshNow() {
        if (!active || !locationIsConfigured() || loading) {
            return;
        }
        refreshTimer.stop();
        startRequest();
    }

    function scheduleNext(delayMs) {
        refreshTimer.stop();
        refreshTimer.interval = Math.max(1, Math.round(delayMs));
        refreshTimer.restart();
    }

    function startRequest() {
        if (!active || !locationIsConfigured() || loading) {
            return;
        }
        if (data !== null && lastSuccessMs > 0 && (Date.now() - lastSuccessMs) > staleAfterMs) {
            stale = true;
        }
        const currentLocation = WeatherApi.parseLocation(latitude, longitude);
        var url = WeatherApi.buildForecastUrl(apiEndpoint, currentLocation.latitude, currentLocation.longitude);
        if (url.length === 0) {
            lastError = "unconfigured";
            stale = data !== null;
            return;
        }
        requestTimeoutTimer.stop();
        refreshTimer.stop();
        lastAttemptMs = Date.now();
        var serial = ++requestSerial;
        var req = new XMLHttpRequest();
        var completed = false;
        xhr = req;
        loading = true;
        req.onreadystatechange = function() {
            if (completed || serial !== source.requestSerial || req !== source.xhr) {
                return;
            }
            if (req.readyState !== XMLHttpRequest.DONE) {
                return;
            }
            completed = true;
            source.handleResponse(serial, req.status, req.responseText);
        };
        req.onerror = function() {
            if (completed || serial !== source.requestSerial || req !== source.xhr) {
                return;
            }
            completed = true;
            source.handleFailure(serial, "network");
        };
        req.open("GET", url, true);
        requestTimeoutTimer.interval = Math.max(1, requestTimeoutMs);
        requestTimeoutTimer.start();
        try {
            req.send();
        } catch (e) {
            completed = true;
            handleFailure(serial, "network");
        }
    }

    function handleResponse(serial, status, responseText) {
        if (serial !== requestSerial) {
            return;
        }
        requestTimeoutTimer.stop();
        xhr = null;
        if (status >= 200 && status < 300) {
            var parsed = WeatherApi.parseForecastResponse(responseText);
            if (!parsed.ok) {
                applyFailure("malformed");
                return;
            }
            loading = false;
            data = parsed.data;
            lastSuccessMs = Date.now();
            stale = false;
            lastError = "";
            consecutiveFailures = 0;
            dataRevision += 1;
            scheduleNext(refreshIntervalMs);
        } else {
            applyFailure(status > 0 ? "http" : "network");
        }
    }

    function handleTimeout() {
        if (!loading || xhr === null) {
            return;
        }
        handleFailure(requestSerial, "timeout");
    }

    function handleFailure(serial, kind) {
        if (serial !== requestSerial) {
            return;
        }
        requestTimeoutTimer.stop();
        requestSerial += 1;
        var req = xhr;
        xhr = null;
        if (req !== null) {
            try {
                req.abort();
            } catch (e) {
            }
        }
        applyFailure(kind);
    }

    function applyFailure(kind) {
        loading = false;
        consecutiveFailures += 1;
        lastError = kind;
        if (data !== null) {
            stale = true;
        }
        if (!active || !locationIsConfigured()) {
            return;
        }
        var shift = Math.min(consecutiveFailures - 1, 4);
        var delay = Math.min(Math.max(1, refreshIntervalMs), Math.max(1, retryBaseMs) * Math.pow(2, shift));
        scheduleNext(delay);
    }

    function abortRequest() {
        requestTimeoutTimer.stop();
        requestSerial += 1;
        var req = xhr;
        xhr = null;
        loading = false;
        if (req !== null) {
            try {
                req.abort();
            } catch (e) {
            }
        }
    }
}
