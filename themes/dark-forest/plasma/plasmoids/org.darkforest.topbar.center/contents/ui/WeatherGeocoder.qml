// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick

import "WeatherApi.js" as WeatherApi

QtObject {
    id: geocoder

    property bool active: false
    property string query: ""
    property string language: "en"
    property string endpoint: WeatherApi.geocodeEndpoint
    property int debounceMs: 400
    property int requestTimeoutMs: 8000
    property int minQueryLength: 2
    property int maxResults: 5

    property var results: []
    property bool loading: false
    property bool debouncePending: false
    property bool emptyResult: false
    property string lastError: ""
    property int requestSerial: 0
    property var xhr: null

    readonly property bool queryValid: isQueryValid()
    readonly property string state: {
        if (!active || !queryValid) {
            return "idle";
        }
        if (loading) {
            return "loading";
        }
        if (debouncePending) {
            return "pending";
        }
        if (lastError.length > 0) {
            return "error";
        }
        if (emptyResult) {
            return "empty";
        }
        if (results.length > 0) {
            return "ready";
        }
        return "idle";
    }

    property Timer debounceTimer: Timer {
        interval: Math.max(0, geocoder.debounceMs)
        repeat: false
        onTriggered: geocoder.startRequest()
    }

    property Timer requestTimeoutTimer: Timer {
        interval: Math.max(1, geocoder.requestTimeoutMs)
        repeat: false
        onTriggered: geocoder.handleTimeout()
    }

    Component.onCompleted: {
        if (active && isQueryValid()) {
            scheduleSearch();
        }
    }

    Component.onDestruction: {
        abortRequest();
        debounceTimer.stop();
    }

    onActiveChanged: {
        if (active && isQueryValid()) {
            scheduleSearch();
        } else {
            resetSearch();
        }
    }

    onQueryChanged: {
        if (active && isQueryValid()) {
            scheduleSearch();
        } else {
            resetSearch();
        }
    }

    function isQueryValid() {
        const text = query === undefined || query === null ? "" : String(query).trim();
        return text.length >= Math.max(1, minQueryLength) && text.length <= 100;
    }

    function errorMessage(kind) {
        switch (kind) {
        case "timeout":
            return i18nc("@info", "Place search timed out");
        case "network":
            return i18nc("@info", "Network unavailable");
        case "http":
            return i18nc("@info", "Geocoding service returned an error");
        case "malformed":
            return i18nc("@info", "Geocoding response could not be read");
        default:
            return i18nc("@info", "Place search failed");
        }
    }

    function resetSearch() {
        debounceTimer.stop();
        abortRequest();
        debouncePending = false;
        loading = false;
        emptyResult = false;
        lastError = "";
        results = [];
    }

    function scheduleSearch() {
        debounceTimer.stop();
        abortRequest();
        loading = false;
        emptyResult = false;
        lastError = "";
        results = [];
        debouncePending = true;
        debounceTimer.interval = Math.max(0, debounceMs);
        debounceTimer.restart();
    }

    function searchNow() {
        if (!active || !isQueryValid() || loading) {
            return;
        }
        debounceTimer.stop();
        debouncePending = false;
        startRequest();
    }

    function startRequest() {
        if (!active || !isQueryValid() || loading) {
            return;
        }
        debounceTimer.stop();
        debouncePending = false;
        const url = WeatherApi.buildGeocodeUrl(endpoint, query, language, maxResults);
        if (url.length === 0) {
            return;
        }
        requestTimeoutTimer.stop();
        const serial = ++requestSerial;
        const req = new XMLHttpRequest();
        let completed = false;
        xhr = req;
        loading = true;
        emptyResult = false;
        lastError = "";
        results = [];
        req.onreadystatechange = function() {
            if (completed || serial !== geocoder.requestSerial || req !== geocoder.xhr) {
                return;
            }
            if (req.readyState !== XMLHttpRequest.DONE) {
                return;
            }
            completed = true;
            geocoder.handleResponse(serial, req.status, req.responseText);
        };
        req.onerror = function() {
            if (completed || serial !== geocoder.requestSerial || req !== geocoder.xhr) {
                return;
            }
            completed = true;
            geocoder.handleFailure(serial, "network");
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
        loading = false;
        if (status >= 200 && status < 300) {
            const parsed = WeatherApi.parseGeocodeResponse(responseText);
            if (!parsed.ok) {
                applyFailure("malformed");
                return;
            }
            results = parsed.results.slice(0, Math.max(1, Math.min(8, maxResults)));
            emptyResult = results.length === 0;
            lastError = "";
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
        const req = xhr;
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
        emptyResult = false;
        results = [];
        lastError = kind;
    }

    function abortRequest() {
        requestTimeoutTimer.stop();
        requestSerial += 1;
        const req = xhr;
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
