// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts

import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore

import "WeatherApi.js" as WeatherApi

PlasmaCore.AppletPopup {
    id: popup

    required property QtObject style
    required property QtObject source
    property Item anchorItem: null
    // While true, native hideOnWindowDeactivate is held off until this popup
    // window reports active, so an outgoing popup's focus-loss event cannot
    // dismiss an intentional switch target.
    property bool deactivateGuard: false
    property string geocodeEndpoint: WeatherApi.geocodeEndpoint
    property int geocodeDebounceMs: 400
    property int geocodeRequestTimeoutMs: 8000

    property bool editorOpen: false
    property bool editorCoordinateMode: false
    property string searchQuery: ""
    property int selectedResultIndex: -1
    property string coordinateLatText: ""
    property string coordinateLonText: ""
    property string coordinateLabelText: ""
    property string coordinateError: ""
    property string confirmationText: ""
    property real contentReveal: 1

    readonly property int maxResultsShown: 5
    readonly property real actionHeight: 24
    readonly property real searchFieldHeight: 28
    readonly property real editorStatusHeight: 40
    readonly property real resultRowHeight: 34
    readonly property real resultRowSpacing: 2
    readonly property real coordinateGroupHeight: 42
    readonly property real coordinateErrorHeight: 30
    readonly property real modeButtonHeight: 22
    readonly property real editorActionRowHeight: 26
    readonly property real editorSpacing: 6

    readonly property var data: source !== null && source.data !== null && source.data !== undefined ? source.data : null
    readonly property bool ready: source !== null && source.state === "ready" && data !== null
        && data.current !== null && data.current !== undefined
    readonly property var currentData: ready ? data.current : null
    readonly property var forecastDays: ready && data !== null && Array.isArray(data.daily) ? data.daily.slice(0, 3) : []
    readonly property int forecastCount: forecastDays.length

    readonly property real contentWidth: 276
    readonly property real padding: style ? style.popupPadding : 14
    readonly property real headerHeight: 26
    readonly property real headerGap: 6
    readonly property real sectionGap: 8
    readonly property real currentHeight: 58
    readonly property real forecastRowHeight: 28
    readonly property real forecastRowSpacing: 2
    readonly property real footerHeight: 14
    readonly property real messageHeight: 74
    readonly property real forecastHeight: forecastCount > 0
        ? forecastCount * forecastRowHeight + (forecastCount - 1) * forecastRowSpacing
        : 0

    readonly property bool motionEnabled: !(style && style.reduceMotion === true)
    readonly property int motionEaseOut: style && style.motionEaseOut !== undefined ? style.motionEaseOut : Easing.OutCubic
    readonly property string contentSignature: ready && currentData !== null
        ? [String(currentData.weatherCode), String(currentData.isDay), String(currentData.temperatureC),
           String(currentData.apparentC), String(currentData.humidity), String(currentData.windSpeedKmh),
           currentDetailsText, currentSecondaryText, String(forecastCount)].join("|")
        : String(source ? source.state : "")
    property string lastContentSignature: ""

    property WeatherGeocoder geocoder: WeatherGeocoder {
        active: popup.visible && popup.editorOpen && !popup.editorCoordinateMode
        query: (popup.visible && popup.editorOpen && !popup.editorCoordinateMode) ? popup.searchQuery : ""
        language: Qt.locale().name
        endpoint: popup.geocodeEndpoint
        debounceMs: popup.geocodeDebounceMs
        requestTimeoutMs: popup.geocodeRequestTimeoutMs
        maxResults: popup.maxResultsShown
    }
    property Connections geocoderConnections: Connections {
        target: popup.geocoder
        function onResultsChanged(): void {
            popup.selectedResultIndex = -1;
        }
        function onStateChanged(): void {
            popup.pulseContent();
        }
    }
    property Timer confirmationTimer: Timer {
        interval: 2500
        repeat: false
        onTriggered: popup.confirmationText = ""
    }

    property NumberAnimation contentRevealAnimation: NumberAnimation {
        target: popup
        property: "contentReveal"
        to: 1
        duration: popup.style && popup.style.popupStateDuration !== undefined ? popup.style.popupStateDuration : 180
        easing.type: popup.motionEaseOut
    }

    readonly property var geocodeResults: geocoder.results
    readonly property string geocodeState: geocoder.state
    readonly property string geocodeLastError: geocoder.lastError
    readonly property bool searchHasResults: geocodeState === "ready" && geocodeResults.length > 0
    readonly property int shownResultCount: searchHasResults
        ? Math.min(maxResultsShown, geocodeResults.length)
        : 0
    readonly property var shownResults: searchHasResults
        ? geocodeResults.slice(0, shownResultCount)
        : []
    readonly property real resultsListHeight: shownResultCount > 0
        ? shownResultCount * resultRowHeight + (shownResultCount - 1) * resultRowSpacing
        : 0
    readonly property real resultAreaHeight: shownResultCount > 0 ? resultsListHeight : editorStatusHeight
    readonly property real editorSearchBodyHeight: searchFieldHeight + resultAreaHeight
        + modeButtonHeight + editorActionRowHeight + 3 * editorSpacing
    readonly property real editorCoordinateBodyHeight: 2 * coordinateGroupHeight
        + (coordinateError.length > 0 ? coordinateErrorHeight : 0)
        + modeButtonHeight + editorActionRowHeight
        + (coordinateError.length > 0 ? 4 : 3) * editorSpacing
    readonly property real editorHeight: editorCoordinateMode
        ? editorCoordinateBodyHeight
        : editorSearchBodyHeight
    readonly property real bodyHeight: editorOpen
        ? editorHeight
        : (ready ? currentHeight + (forecastCount > 0 ? sectionGap + forecastHeight : 0) : messageHeight)
    readonly property real contentHeight: padding * 2 + headerHeight + headerGap * 2 + 1
        + bodyHeight + sectionGap + footerHeight
        + (editorOpen ? 0 : actionHeight + sectionGap)

    readonly property string titleText: editorOpen
        ? i18nc("@title", "Weather location")
        : (source !== null && source.locationName.length > 0 ? source.locationName : i18nc("@title", "Weather"))
    readonly property string updatedText: ready && source.lastSuccessMs > 0
        ? i18nc("@info", "Updated %1", Qt.formatTime(new Date(source.lastSuccessMs), "HH:mm"))
        : ""
    readonly property string headerRightText: editorOpen
        ? ""
        : (confirmationText.length > 0 ? confirmationText : updatedText)
    readonly property string locationActionLabel: source !== null && source.configured
        ? i18nc("@action:button", "Change location")
        : i18nc("@action:button", "Configure location")
    readonly property string modeButtonLabel: editorCoordinateMode
        ? i18nc("@action:button", "Search by city instead")
        : i18nc("@action:button", "Enter coordinates instead")
    readonly property bool geocodeErrorVisible: editorOpen && !editorCoordinateMode
        && searchQuery.trim().length >= 2 && geocodeState === "error"

    readonly property string currentDetailsText: {
        if (!popup.ready || popup.currentData === null || popup.data === null) {
            return "";
        }
        const cur = popup.currentData;
        const units = popup.source.units;
        const days = popup.data.daily;
        const parts = [];
        if (days && days.length > 0) {
            const day = days[0];
            parts.push(i18nc("@info", "H %1 · L %2",
                WeatherApi.formatTemperatureWithUnit(day.maxC, units),
                WeatherApi.formatTemperatureWithUnit(day.minC, units)));
        }
        parts.push(i18nc("@info", "Feels like %1", WeatherApi.formatTemperatureWithUnit(cur.apparentC, units)));
        if (days && days.length > 0) {
            parts.push(i18nc("@info", "Precip %1",
                WeatherApi.formatPrecipProbability(days[0].precipitationProbability)));
        }
        return parts.join(" · ");
    }

    readonly property string currentSecondaryText: {
        if (!popup.ready || popup.currentData === null) {
            return "";
        }
        const cur = popup.currentData;
        const humidity = cur.humidity === null
            ? "—"
            : Math.round(Math.max(0, Math.min(100, cur.humidity))) + "%";
        return i18nc("@info", "Humidity %1 · Wind %2",
            humidity,
            WeatherApi.formatWind(cur.windSpeedKmh, popup.source.units));
    }

    readonly property string statusTitle: {
        if (!source) {
            return i18nc("@info", "Weather unavailable");
        }
        switch (source.state) {
        case "loading":
        case "idle":
            return i18nc("@info", "Loading weather…");
        case "stale":
            return i18nc("@info", "Weather data is stale");
        case "unconfigured":
            return i18nc("@info", "Weather location not configured");
        default:
            return i18nc("@info", "Weather unavailable");
        }
    }

    readonly property string statusDetail: {
        if (!source) {
            return "";
        }
        switch (source.state) {
        case "loading":
        case "idle":
            return source.locationName.length > 0
                ? i18nc("@info", "Fetching conditions and forecast for %1.", source.locationName)
                : i18nc("@info", "Fetching current conditions and forecast.");
        case "stale":
            return source.lastSuccessMs > 0
                ? i18nc("@info", "Last successful update at %1. Retrying automatically.",
                    Qt.formatTime(new Date(source.lastSuccessMs), "HH:mm"))
                : i18nc("@info", "Retrying automatically.");
        case "unconfigured":
            return i18nc("@info", "Use Change location to configure a city or approximate coordinates.");
        default:
            return source.errorMessage(source.lastError) + " "
                + i18nc("@info", "Retrying automatically.");
        }
    }

    readonly property string geocodeStatusText: {
        const query = popup.searchQuery.trim();
        if (query.length < 2) {
            return i18nc("@info", "Type a city or place name (at least 2 characters).");
        }
        switch (popup.geocodeState) {
        case "pending":
        case "loading":
            return i18nc("@info", "Searching places…");
        case "empty":
            return i18nc("@info", "No matching places. Try another spelling or enter coordinates.");
        case "error":
            return popup.geocoder.errorMessage(popup.geocodeLastError);
        default:
            return i18nc("@info", "Type a city or place name.");
        }
    }

    signal closeRequested()
    signal closed()
    signal locationSaveRequested(string latitude, string longitude, string locationName)
    signal locationClearRequested()

    visualParent: anchorItem
    popupDirection: Qt.BottomEdge
    animated: motionEnabled
    hideOnWindowDeactivate: !deactivateGuard

    onVisibleChanged: {
        if (visible) {
            requestActivate();
        } else {
            contentRevealAnimation.stop();
            contentReveal = 1;
            confirmationTimer.stop();
            confirmationText = "";
            closeEditor();
            popup.closed();
        }
    }

    function refreshDataMotion() {
        const signature = popup.contentSignature;
        if (signature === popup.lastContentSignature) {
            return;
        }
        popup.lastContentSignature = signature;
        popup.pulseContent();
    }

    onContentSignatureChanged: {
        if (popup.lastContentSignature.length > 0) {
            popup.refreshDataMotion();
        }
    }

    Component.onCompleted: {
        popup.lastContentSignature = popup.contentSignature;
    }

    property Connections sourceConnections: Connections {
        target: popup.source
        function onStateChanged(): void {
            popup.refreshDataMotion();
        }
        function onDataRevisionChanged(): void {
            popup.refreshDataMotion();
        }
    }

    onEditorOpenChanged: {
        pulseContent();
        if (editorOpen) {
            Qt.callLater(function() {
                popup.focusEditorField();
            });
        } else {
            Qt.callLater(function() {
                if (popup.visible) {
                    popupRoot.forceActiveFocus();
                }
            });
        }
    }

    onEditorCoordinateModeChanged: {
        if (editorOpen) {
            Qt.callLater(function() {
                popup.focusEditorField();
            });
        }
    }

    function forecastDayLabel(iso, index) {
        if (index === 0) {
            return i18nc("@info:day", "Today");
        }
        if (index === 1) {
            return i18nc("@info:day", "Tomorrow");
        }
        const date = WeatherApi.parseIsoDate(iso);
        return date ? Qt.locale().dayName(date.getDay(), Locale.ShortFormat) : "—";
    }

    function resultSecondaryText(result) {
        const parts = [];
        if (result.admin1 && result.admin1.length > 0) {
            parts.push(result.admin1);
        }
        if (result.country && result.country.length > 0) {
            parts.push(result.country);
        }
        if (parts.length === 0) {
            return WeatherApi.formatCoordinate(result.latitude) + ", " + WeatherApi.formatCoordinate(result.longitude);
        }
        return parts.join(" · ");
    }

    function openEditor() {
        confirmationTimer.stop();
        confirmationText = "";
        searchQuery = "";
        selectedResultIndex = -1;
        coordinateLatText = "";
        coordinateLonText = "";
        coordinateLabelText = "";
        coordinateError = "";
        editorCoordinateMode = false;
        editorOpen = true;
    }

    function closeEditor() {
        editorOpen = false;
        editorCoordinateMode = false;
        searchQuery = "";
        selectedResultIndex = -1;
        coordinateLatText = "";
        coordinateLonText = "";
        coordinateLabelText = "";
        coordinateError = "";
        if (geocoder) {
            geocoder.debounceTimer.stop();
            geocoder.abortRequest();
        }
    }

    function cancelEditor() {
        closeEditor();
    }

    function toggleCoordinateMode() {
        coordinateError = "";
        selectedResultIndex = -1;
        editorCoordinateMode = !editorCoordinateMode;
        pulseContent();
    }

    function focusEditorField() {
        if (!editorOpen) {
            return;
        }
        if (editorCoordinateMode) {
            coordinateLatField.forceActiveFocus();
        } else {
            searchField.forceActiveFocus();
        }
    }

    function focusSearchField() {
        searchField.forceActiveFocus();
    }

    function focusResult(index) {
        if (index < 0 || index >= shownResults.length) {
            return;
        }
        const item = resultRepeater.itemAt(index);
        if (item) {
            selectedResultIndex = index;
            item.forceActiveFocus();
        }
    }

    function retryGeocode() {
        geocoder.searchNow();
    }

    function pulseContent() {
        if (!popup.animated) {
            return;
        }
        contentReveal = 0.72;
        contentRevealAnimation.restart();
    }

    function showConfirmation(text) {
        confirmationText = text;
        confirmationTimer.restart();
    }

    function saveLocation(latitude, longitude, locationName) {
        const normalized = WeatherApi.normalizeManualLocation(latitude, longitude, locationName);
        if (!normalized.valid) {
            return false;
        }
        locationSaveRequested(normalized.latitude, normalized.longitude, normalized.locationName);
        closeEditor();
        showConfirmation(i18nc("@info", "Location saved"));
        return true;
    }

    function acceptGeocodeResult(result) {
        if (!result) {
            return false;
        }
        return saveLocation(result.latitude, result.longitude, result.displayName);
    }

    function submitCoordinates() {
        const normalized = WeatherApi.normalizeManualLocation(
            coordinateLatText, coordinateLonText, coordinateLabelText);
        if (!normalized.valid) {
            coordinateError = i18nc("@info", "Enter a valid latitude (-90 to 90) and longitude (-180 to 180).");
            return false;
        }
        coordinateError = "";
        locationSaveRequested(normalized.latitude, normalized.longitude, normalized.locationName);
        closeEditor();
        showConfirmation(i18nc("@info", "Location saved"));
        return true;
    }

    function clearLocation() {
        locationClearRequested();
        closeEditor();
        showConfirmation(i18nc("@info", "Location cleared"));
    }

    function handleEscape() {
        if (editorOpen) {
            cancelEditor();
        } else {
            closeRequested();
        }
    }

    component EditorField: QQC2.TextField {
        id: field

        required property QtObject style
        property string accessibleLabel: ""

        implicitHeight: 28
        leftPadding: 7
        rightPadding: 7
        topPadding: 0
        bottomPadding: 0
        verticalAlignment: TextInput.AlignVCenter
        selectByMouse: true
        color: field.style.textPrimary
        placeholderTextColor: field.style.textMuted
        font.family: field.style.fontFamily
        font.pixelSize: field.style.bodyPixelSize
        inputMethodHints: Qt.ImhNoPredictiveText
        Accessible.name: field.accessibleLabel.length > 0 ? field.accessibleLabel : field.placeholderText

        background: Rectangle {
            radius: field.style.buttonRadius
            color: field.style.trackColor
            border.width: 1
            border.color: field.activeFocus ? field.style.accent : field.style.moduleBorderColor
            Behavior on border.color {
                ColorAnimation { duration: field.style.duration; easing.type: popup.motionEaseOut }
            }
        }

        Keys.onPressed: event => {
            if (event.key === Qt.Key_Escape) {
                popup.handleEscape();
                event.accepted = true;
            }
        }
    }

    component TextButton: QQC2.AbstractButton {
        id: button

        required property QtObject style
        property string label: ""
        property string accessibleLabel: ""
        property bool primary: false

        implicitHeight: 24
        implicitWidth: Math.max(48, Math.ceil(labelMetrics.advanceWidth) + 20)
        hoverEnabled: true
        focusPolicy: Qt.StrongFocus
        Accessible.role: Accessible.Button
        Accessible.name: button.accessibleLabel.length > 0 ? button.accessibleLabel : button.label
        Accessible.onPressAction: button.clicked()

        TextMetrics {
            id: labelMetrics
            font.family: button.style ? button.style.fontFamily : ""
            font.pixelSize: button.style ? Math.max(10, button.style.bodyPixelSize - 1) : 11
            font.weight: Font.Medium
            text: button.label
        }

        background: Rectangle {
            radius: button.style.buttonRadius
            color: button.down
                ? button.style.pressedColor
                : ((button.hovered || button.activeFocus)
                    ? button.style.hoverColor
                    : (button.primary ? button.style.accentSoft : "transparent"))
            border.width: button.activeFocus ? 1 : 0
            border.color: button.style.accent
            Behavior on color {
                ColorAnimation { duration: button.style.duration; easing.type: popup.motionEaseOut }
            }
        }

        contentItem: Text {
            text: button.label
            textFormat: Text.PlainText
            font.family: button.style.fontFamily
            font.pixelSize: Math.max(10, button.style.bodyPixelSize - 1)
            font.weight: Font.Medium
            color: button.enabled
                ? (button.primary ? button.style.textPrimary : button.style.textSecondary)
                : button.style.textMuted
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
            maximumLineCount: 1
            wrapMode: Text.NoWrap
        }

        Keys.onPressed: event => {
            if (event.key === Qt.Key_Escape) {
                popup.handleEscape();
                event.accepted = true;
            }
        }
    }

    component ResultRow: Rectangle {
        id: row

        required property QtObject style
        required property var result
        required property int rowIndex

        objectName: "weatherGeocodeResultRow"
        activeFocusOnTab: true
        radius: style.buttonRadius
        color: rowMouse.pressed
            ? style.pressedColor
            : ((activeFocus || rowHover.hovered) ? style.hoverColor : "transparent")
        border.width: activeFocus ? 1 : 0
        border.color: style.accent
        Accessible.role: Accessible.Button
        Accessible.name: i18nc("@info:accessibility", "Use weather location %1, latitude %2, longitude %3",
            row.result.displayName,
            WeatherApi.formatCoordinate(row.result.latitude),
            WeatherApi.formatCoordinate(row.result.longitude))
        Accessible.description: popup.resultSecondaryText(row.result)
        Accessible.onPressAction: row.accept()

        Behavior on color {
            ColorAnimation { duration: row.style.duration; easing.type: popup.motionEaseOut }
        }

        HoverHandler { id: rowHover }

        function accept() {
            popup.acceptGeocodeResult(row.result);
        }

        onActiveFocusChanged: {
            if (activeFocus) {
                popup.selectedResultIndex = row.rowIndex;
            }
        }

        Keys.onPressed: event => {
            switch (event.key) {
            case Qt.Key_Return:
            case Qt.Key_Enter:
            case Qt.Key_Space:
                row.accept();
                event.accepted = true;
                break;
            case Qt.Key_Down:
                if (row.rowIndex + 1 < popup.shownResults.length) {
                    popup.focusResult(row.rowIndex + 1);
                } else {
                    modeButton.forceActiveFocus();
                }
                event.accepted = true;
                break;
            case Qt.Key_Up:
                if (row.rowIndex > 0) {
                    popup.focusResult(row.rowIndex - 1);
                } else {
                    popup.focusSearchField();
                }
                event.accepted = true;
                break;
            case Qt.Key_Escape:
                popup.handleEscape();
                event.accepted = true;
                break;
            }
        }

        ColumnLayout {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: 6
            anchors.rightMargin: 6
            anchors.verticalCenter: parent.verticalCenter
            spacing: 0

            Text {
                objectName: "weatherGeocodeResultName"
                Layout.fillWidth: true
                text: row.result.name
                textFormat: Text.PlainText
                font.family: row.style.fontFamily
                font.pixelSize: Math.max(10, row.style.bodyPixelSize - 1)
                font.weight: Font.Medium
                color: row.style.textPrimary
                elide: Text.ElideRight
                maximumLineCount: 1
                wrapMode: Text.NoWrap
            }

            Text {
                objectName: "weatherGeocodeResultSecondary"
                Layout.fillWidth: true
                text: popup.resultSecondaryText(row.result)
                textFormat: Text.PlainText
                font.family: row.style.fontFamily
                font.pixelSize: row.style.smallPixelSize
                color: row.style.textSecondary
                elide: Text.ElideRight
                maximumLineCount: 1
                wrapMode: Text.NoWrap
            }
        }

        MouseArea {
            id: rowMouse
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.LeftButton
            cursorShape: Qt.PointingHandCursor
            onPressed: row.forceActiveFocus()
            onClicked: row.accept()
        }
    }

    mainItem: Item {
        id: popupRoot

        focus: true
        implicitWidth: popup.contentWidth
        implicitHeight: popup.contentHeight
        Layout.minimumWidth: popup.contentWidth
        Layout.preferredWidth: popup.contentWidth
        Layout.minimumHeight: popup.contentHeight
        Layout.preferredHeight: popup.contentHeight

        // Popup background and blur are owned by the native
        // PlasmaCore.AppletPopup DialogBackground/theme layer; content keeps
        // only theme-aware text, borders and controls above it.

        Keys.onEscapePressed: popup.handleEscape()

        Shortcut {
            sequence: "Escape"
            enabled: popup.visible
            context: Qt.WindowShortcut
            onActivated: popup.handleEscape()
        }

        ColumnLayout {
            id: content
            anchors.fill: parent
            anchors.margins: popup.padding
            spacing: 0
            opacity: popup.contentReveal

            RowLayout {
                Layout.fillWidth: true
                Layout.preferredHeight: popup.headerHeight
                Layout.maximumHeight: popup.headerHeight
                spacing: 6

                Text {
                    objectName: "weatherPopupTitle"
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignVCenter
                    text: popup.titleText
                    textFormat: Text.PlainText
                    font.family: popup.style.fontFamily
                    font.pixelSize: popup.style.clockPixelSize + 1
                    font.weight: Font.DemiBold
                    color: popup.style.textPrimary
                    elide: Text.ElideRight
                    maximumLineCount: 1
                    wrapMode: Text.NoWrap
                }

                Text {
                    objectName: "weatherPopupUpdated"
                    Layout.alignment: Qt.AlignVCenter
                    text: popup.headerRightText
                    textFormat: Text.PlainText
                    font.family: popup.style.fontFamily
                    font.pixelSize: popup.style.smallPixelSize
                    font.weight: Font.Normal
                    color: popup.style.textMuted
                    elide: Text.ElideRight
                    maximumLineCount: 1
                    wrapMode: Text.NoWrap
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 1
                Layout.topMargin: popup.headerGap
                Layout.bottomMargin: popup.headerGap
                color: popup.style.moduleBorderColor
            }

            ColumnLayout {
                id: readyBody
                visible: !popup.editorOpen && popup.ready
                Layout.fillWidth: true
                Layout.preferredHeight: (!popup.editorOpen && popup.ready) ? popup.bodyHeight : 0
                Layout.maximumHeight: (!popup.editorOpen && popup.ready) ? popup.bodyHeight : 0
                spacing: popup.sectionGap

                RowLayout {
                    Layout.fillWidth: true
                    Layout.preferredHeight: popup.currentHeight
                    Layout.maximumHeight: popup.currentHeight
                    spacing: 10

                    Kirigami.Icon {
                        objectName: "weatherPopupIcon"
                        Layout.preferredWidth: 36
                        Layout.preferredHeight: 36
                        Layout.alignment: Qt.AlignVCenter
                        source: popup.currentData !== null
                            ? WeatherApi.weatherIcon(popup.currentData.weatherCode, popup.currentData.isDay)
                            : "weather-none-available-symbolic"
                        color: popup.style.textPrimary
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignVCenter
                        spacing: 1

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            Text {
                                objectName: "weatherPopupTemperature"
                                Layout.alignment: Qt.AlignBaseline
                                text: popup.currentData !== null
                                    ? WeatherApi.formatTemperatureWithUnit(popup.currentData.temperatureC, popup.source.units)
                                    : "—"
                                textFormat: Text.PlainText
                                font.family: popup.style.fontFamily
                                font.pixelSize: popup.style.clockPixelSize + 15
                                font.weight: Font.DemiBold
                                color: popup.style.textPrimary
                            }

                            Text {
                                objectName: "weatherPopupCondition"
                                Layout.fillWidth: true
                                Layout.alignment: Qt.AlignBaseline
                                text: popup.currentData !== null
                                    ? WeatherApi.conditionText(popup.currentData.weatherCode)
                                    : ""
                                textFormat: Text.PlainText
                                font.family: popup.style.fontFamily
                                font.pixelSize: popup.style.bodyPixelSize
                                font.weight: Font.Medium
                                color: popup.style.textPrimary
                                elide: Text.ElideRight
                                maximumLineCount: 1
                                wrapMode: Text.NoWrap
                            }
                        }

                        Text {
                            objectName: "weatherPopupDetails"
                            Layout.fillWidth: true
                            text: popup.currentDetailsText
                            textFormat: Text.PlainText
                            font.family: popup.style.fontFamily
                            font.pixelSize: popup.style.smallPixelSize
                            color: popup.style.textSecondary
                            elide: Text.ElideRight
                            maximumLineCount: 1
                            wrapMode: Text.NoWrap
                        }

                        Text {
                            objectName: "weatherPopupSecondaryDetails"
                            Layout.fillWidth: true
                            text: popup.currentSecondaryText
                            textFormat: Text.PlainText
                            font.family: popup.style.fontFamily
                            font.pixelSize: popup.style.smallPixelSize
                            color: popup.style.textMuted
                            elide: Text.ElideRight
                            maximumLineCount: 1
                            wrapMode: Text.NoWrap
                        }
                    }
                }

                Column {
                    id: forecastColumn
                    visible: popup.forecastCount > 0
                    Layout.fillWidth: true
                    Layout.preferredHeight: popup.forecastHeight
                    Layout.maximumHeight: popup.forecastHeight
                    spacing: popup.forecastRowSpacing

                    Repeater {
                        model: popup.forecastDays

                        RowLayout {
                            id: forecastRow

                            required property var modelData
                            required property int index

                            width: forecastColumn.width
                            height: popup.forecastRowHeight
                            spacing: 4

                            Text {
                                objectName: "weatherPopupForecastDay"
                                Layout.preferredWidth: 56
                                Layout.alignment: Qt.AlignVCenter
                                text: popup.forecastDayLabel(forecastRow.modelData.date, forecastRow.index)
                                textFormat: Text.PlainText
                                font.family: popup.style.fontFamily
                                font.pixelSize: popup.style.smallPixelSize
                                font.weight: forecastRow.index === 0 ? Font.DemiBold : Font.Medium
                                color: forecastRow.index === 0 ? popup.style.textPrimary : popup.style.textSecondary
                                elide: Text.ElideRight
                                maximumLineCount: 1
                                wrapMode: Text.NoWrap
                            }

                            Kirigami.Icon {
                                Layout.preferredWidth: 16
                                Layout.preferredHeight: 16
                                Layout.alignment: Qt.AlignVCenter
                                source: WeatherApi.weatherIcon(forecastRow.modelData.weatherCode, true)
                                color: popup.style.textPrimary
                                opacity: 0.9
                            }

                            Text {
                                objectName: "weatherPopupForecastCondition"
                                Layout.fillWidth: true
                                Layout.alignment: Qt.AlignVCenter
                                text: WeatherApi.conditionText(forecastRow.modelData.weatherCode)
                                textFormat: Text.PlainText
                                font.family: popup.style.fontFamily
                                font.pixelSize: popup.style.smallPixelSize
                                color: popup.style.textSecondary
                                elide: Text.ElideRight
                                maximumLineCount: 1
                                wrapMode: Text.NoWrap
                            }

                            Text {
                                objectName: "weatherPopupForecastPrecip"
                                Layout.preferredWidth: 32
                                Layout.alignment: Qt.AlignVCenter
                                horizontalAlignment: Text.AlignRight
                                text: WeatherApi.formatPrecipProbability(forecastRow.modelData.precipitationProbability)
                                textFormat: Text.PlainText
                                font.family: popup.style.fontFamily
                                font.pixelSize: popup.style.smallPixelSize
                                color: popup.style.textSecondary
                            }

                            Text {
                                objectName: "weatherPopupForecastTemperature"
                                Layout.preferredWidth: 62
                                Layout.alignment: Qt.AlignVCenter
                                horizontalAlignment: Text.AlignRight
                                text: WeatherApi.formatTemperatureShort(forecastRow.modelData.maxC, popup.source.units)
                                    + " / "
                                    + WeatherApi.formatTemperatureShort(forecastRow.modelData.minC, popup.source.units)
                                textFormat: Text.PlainText
                                font.family: popup.style.fontFamily
                                font.pixelSize: popup.style.smallPixelSize
                                font.weight: Font.Medium
                                color: popup.style.textPrimary
                            }
                        }
                    }
                }
            }

            RowLayout {
                id: messageBody
                visible: !popup.editorOpen && !popup.ready
                Layout.fillWidth: true
                Layout.preferredHeight: (!popup.editorOpen && !popup.ready) ? popup.messageHeight : 0
                Layout.maximumHeight: (!popup.editorOpen && !popup.ready) ? popup.messageHeight : 0
                spacing: 10

                Kirigami.Icon {
                    Layout.preferredWidth: 28
                    Layout.preferredHeight: 28
                    Layout.alignment: Qt.AlignTop
                    source: "weather-none-available-symbolic"
                    color: popup.style.textMuted
                    opacity: 0.8
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    spacing: 3

                    Text {
                        objectName: "weatherPopupStatusTitle"
                        Layout.fillWidth: true
                        text: popup.statusTitle
                        textFormat: Text.PlainText
                        font.family: popup.style.fontFamily
                        font.pixelSize: popup.style.bodyPixelSize
                        font.weight: Font.DemiBold
                        color: popup.style.textPrimary
                        elide: Text.ElideRight
                        maximumLineCount: 1
                        wrapMode: Text.NoWrap
                    }

                    Text {
                        objectName: "weatherPopupStatusDetail"
                        Layout.fillWidth: true
                        text: popup.statusDetail
                        textFormat: Text.PlainText
                        font.family: popup.style.fontFamily
                        font.pixelSize: popup.style.smallPixelSize
                        color: popup.style.textSecondary
                        wrapMode: Text.WordWrap
                        maximumLineCount: 3
                        elide: Text.ElideRight
                    }
                }
            }

            ColumnLayout {
                id: editorBody
                visible: popup.editorOpen
                Layout.fillWidth: true
                Layout.preferredHeight: popup.editorOpen ? popup.editorHeight : 0
                Layout.maximumHeight: popup.editorOpen ? popup.editorHeight : 0
                spacing: popup.editorSpacing

                EditorField {
                    id: searchField
                    objectName: "weatherGeocodeSearchField"
                    visible: popup.editorOpen && !popup.editorCoordinateMode
                    Layout.fillWidth: true
                    Layout.preferredHeight: popup.searchFieldHeight
                    style: popup.style
                    accessibleLabel: i18nc("@info:accessibility", "City or place name")
                    placeholderText: i18nc("@info:placeholder", "City or place name")
                    maximumLength: 100
                    inputMethodHints: Qt.ImhNoPredictiveText
                    text: popup.searchQuery
                    onTextEdited: popup.searchQuery = text
                    onActiveFocusChanged: {
                        if (activeFocus) {
                            popup.selectedResultIndex = -1;
                        }
                    }
                    Keys.onPressed: event => {
                        switch (event.key) {
                        case Qt.Key_Down:
                            if (popup.shownResults.length > 0) {
                                popup.focusResult(0);
                            }
                            event.accepted = true;
                            break;
                        case Qt.Key_Return:
                        case Qt.Key_Enter:
                            if (popup.selectedResultIndex >= 0
                                && popup.selectedResultIndex < popup.shownResults.length) {
                                popup.acceptGeocodeResult(popup.shownResults[popup.selectedResultIndex]);
                            } else {
                                popup.geocoder.searchNow();
                            }
                            event.accepted = true;
                            break;
                        case Qt.Key_Escape:
                            popup.handleEscape();
                            event.accepted = true;
                            break;
                        }
                    }
                }

                Item {
                    id: resultArea
                    objectName: "weatherGeocodeResultArea"
                    visible: popup.editorOpen && !popup.editorCoordinateMode
                    Layout.fillWidth: true
                    Layout.preferredHeight: popup.resultAreaHeight
                    Layout.maximumHeight: popup.resultAreaHeight

                    Column {
                        id: resultColumn
                        visible: popup.searchHasResults
                        width: parent.width
                        spacing: popup.resultRowSpacing

                        Repeater {
                            id: resultRepeater
                            model: popup.shownResults

                            ResultRow {
                                required property var modelData
                                required property int index

                                style: popup.style
                                result: modelData
                                rowIndex: index
                                width: resultColumn.width
                                height: popup.resultRowHeight
                            }
                        }
                    }

                    RowLayout {
                        visible: !popup.searchHasResults
                        anchors.fill: parent
                        spacing: 6

                        Text {
                            objectName: "weatherGeocodeStatus"
                            Layout.fillWidth: true
                            Layout.alignment: Qt.AlignVCenter
                            text: popup.geocodeStatusText
                            textFormat: Text.PlainText
                            font.family: popup.style.fontFamily
                            font.pixelSize: popup.style.smallPixelSize
                            color: popup.geocodeState === "error"
                                ? Kirigami.Theme.negativeTextColor
                                : popup.style.textMuted
                            wrapMode: Text.WordWrap
                            maximumLineCount: 2
                            elide: Text.ElideRight
                        }

                        TextButton {
                            id: retryGeocodeButton
                            objectName: "weatherGeocodeRetryButton"
                            visible: popup.geocodeErrorVisible
                            style: popup.style
                            label: i18nc("@action:button", "Retry")
                            accessibleLabel: i18nc("@action:button", "Retry place search")
                            Layout.alignment: Qt.AlignVCenter
                            Layout.preferredHeight: 24
                            onClicked: popup.retryGeocode()
                        }
                    }
                }

                RowLayout {
                    id: coordinateFieldsRow
                    visible: popup.editorOpen && popup.editorCoordinateMode
                    Layout.fillWidth: true
                    Layout.preferredHeight: popup.coordinateGroupHeight
                    Layout.maximumHeight: popup.coordinateGroupHeight
                    spacing: 6

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1

                        Text {
                            text: i18nc("@label", "Latitude")
                            textFormat: Text.PlainText
                            font.family: popup.style.fontFamily
                            font.pixelSize: Math.max(8, popup.style.smallPixelSize - 1)
                            font.weight: Font.Medium
                            color: popup.style.textSecondary
                        }

                        EditorField {
                            id: coordinateLatField
                            objectName: "weatherCoordinateLatitudeField"
                            Layout.fillWidth: true
                            Layout.preferredHeight: popup.searchFieldHeight
                            style: popup.style
                            accessibleLabel: i18nc("@info:accessibility", "Approximate latitude, -90 to 90")
                            placeholderText: i18nc("@info:placeholder", "e.g. 00.000")
                            maximumLength: 12
                            inputMethodHints: Qt.ImhFormattedNumbersOnly | Qt.ImhNoPredictiveText
                            text: popup.coordinateLatText
                            onTextEdited: {
                                popup.coordinateLatText = text;
                                if (popup.coordinateError.length > 0) {
                                    popup.coordinateError = "";
                                }
                            }
                            Keys.onPressed: event => {
                                switch (event.key) {
                                case Qt.Key_Return:
                                case Qt.Key_Enter:
                                    popup.submitCoordinates();
                                    event.accepted = true;
                                    break;
                                case Qt.Key_Escape:
                                    popup.handleEscape();
                                    event.accepted = true;
                                    break;
                                }
                            }
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1

                        Text {
                            text: i18nc("@label", "Longitude")
                            textFormat: Text.PlainText
                            font.family: popup.style.fontFamily
                            font.pixelSize: Math.max(8, popup.style.smallPixelSize - 1)
                            font.weight: Font.Medium
                            color: popup.style.textSecondary
                        }

                        EditorField {
                            id: coordinateLonField
                            objectName: "weatherCoordinateLongitudeField"
                            Layout.fillWidth: true
                            Layout.preferredHeight: popup.searchFieldHeight
                            style: popup.style
                            accessibleLabel: i18nc("@info:accessibility", "Approximate longitude, -180 to 180")
                            placeholderText: i18nc("@info:placeholder", "e.g. 00.000")
                            maximumLength: 12
                            inputMethodHints: Qt.ImhFormattedNumbersOnly | Qt.ImhNoPredictiveText
                            text: popup.coordinateLonText
                            onTextEdited: {
                                popup.coordinateLonText = text;
                                if (popup.coordinateError.length > 0) {
                                    popup.coordinateError = "";
                                }
                            }
                            Keys.onPressed: event => {
                                switch (event.key) {
                                case Qt.Key_Return:
                                case Qt.Key_Enter:
                                    popup.submitCoordinates();
                                    event.accepted = true;
                                    break;
                                case Qt.Key_Escape:
                                    popup.handleEscape();
                                    event.accepted = true;
                                    break;
                                }
                            }
                        }
                    }
                }

                ColumnLayout {
                    id: coordinateLabelGroup
                    visible: popup.editorOpen && popup.editorCoordinateMode
                    Layout.fillWidth: true
                    Layout.preferredHeight: popup.coordinateGroupHeight
                    Layout.maximumHeight: popup.coordinateGroupHeight
                    spacing: 1

                    Text {
                        text: i18nc("@label", "Label (optional)")
                        textFormat: Text.PlainText
                        font.family: popup.style.fontFamily
                        font.pixelSize: Math.max(8, popup.style.smallPixelSize - 1)
                        font.weight: Font.Medium
                        color: popup.style.textSecondary
                    }

                    EditorField {
                        id: coordinateLabelField
                        objectName: "weatherCoordinateLabelField"
                        Layout.fillWidth: true
                        Layout.preferredHeight: popup.searchFieldHeight
                        style: popup.style
                        accessibleLabel: i18nc("@info:accessibility", "Location label, optional")
                        placeholderText: i18nc("@info:placeholder", "Shown in the top bar")
                        maximumLength: 60
                        text: popup.coordinateLabelText
                        onTextEdited: popup.coordinateLabelText = text
                        Keys.onPressed: event => {
                            switch (event.key) {
                            case Qt.Key_Return:
                            case Qt.Key_Enter:
                                popup.submitCoordinates();
                                event.accepted = true;
                                break;
                            case Qt.Key_Escape:
                                popup.handleEscape();
                                event.accepted = true;
                                break;
                            }
                        }
                    }
                }

                Text {
                    id: coordinateErrorText
                    objectName: "weatherLocationCoordinateError"
                    visible: popup.editorOpen && popup.editorCoordinateMode && popup.coordinateError.length > 0
                    Layout.fillWidth: true
                    Layout.preferredHeight: visible ? popup.coordinateErrorHeight : 0
                    Layout.maximumHeight: visible ? popup.coordinateErrorHeight : 0
                    text: popup.coordinateError
                    textFormat: Text.PlainText
                    font.family: popup.style.fontFamily
                    font.pixelSize: popup.style.smallPixelSize
                    color: Kirigami.Theme.negativeTextColor
                    wrapMode: Text.WordWrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                    verticalAlignment: Text.AlignVCenter
                }

                TextButton {
                    id: modeButton
                    objectName: "weatherLocationModeButton"
                    visible: popup.editorOpen
                    style: popup.style
                    label: popup.modeButtonLabel
                    accessibleLabel: popup.modeButtonLabel
                    Layout.alignment: Qt.AlignLeft
                    Layout.preferredHeight: popup.modeButtonHeight
                    Layout.maximumHeight: popup.modeButtonHeight
                    onClicked: popup.toggleCoordinateMode()
                }

                RowLayout {
                    id: editorActions
                    visible: popup.editorOpen
                    Layout.fillWidth: true
                    Layout.preferredHeight: popup.editorActionRowHeight
                    Layout.maximumHeight: popup.editorActionRowHeight
                    spacing: 6

                    TextButton {
                        id: clearLocationButton
                        objectName: "weatherLocationClearButton"
                        visible: popup.source !== null && popup.source.configured
                        style: popup.style
                        label: i18nc("@action:button", "Clear location")
                        accessibleLabel: i18nc("@action:button", "Clear saved weather location")
                        Layout.alignment: Qt.AlignVCenter
                        Layout.preferredHeight: 24
                        onClicked: popup.clearLocation()
                    }

                    Item {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 1
                    }

                    TextButton {
                        id: cancelButton
                        objectName: "weatherLocationCancelButton"
                        style: popup.style
                        label: i18nc("@action:button", "Cancel")
                        accessibleLabel: i18nc("@action:button", "Cancel weather location editing")
                        Layout.alignment: Qt.AlignVCenter
                        Layout.preferredHeight: 24
                        onClicked: popup.cancelEditor()
                    }

                    TextButton {
                        id: saveLocationButton
                        objectName: "weatherLocationSaveButton"
                        visible: popup.editorCoordinateMode
                        primary: true
                        style: popup.style
                        label: i18nc("@action:button", "Save location")
                        accessibleLabel: i18nc("@action:button", "Save coordinates as weather location")
                        Layout.alignment: Qt.AlignVCenter
                        Layout.preferredHeight: 24
                        onClicked: popup.submitCoordinates()
                    }
                }
            }

            TextButton {
                id: locationActionButton
                objectName: "weatherLocationActionButton"
                visible: !popup.editorOpen
                style: popup.style
                label: popup.locationActionLabel
                accessibleLabel: popup.locationActionLabel
                Layout.fillWidth: true
                Layout.topMargin: popup.sectionGap
                Layout.preferredHeight: popup.actionHeight
                Layout.maximumHeight: popup.actionHeight
                onClicked: popup.openEditor()
            }

            Text {
                id: attribution
                objectName: "weatherPopupAttribution"
                Layout.fillWidth: true
                Layout.topMargin: popup.sectionGap
                Layout.preferredHeight: popup.footerHeight
                Layout.maximumHeight: popup.footerHeight
                verticalAlignment: Text.AlignVCenter
                textFormat: Text.StyledText
                text: i18nc("@info:credit", "Weather data and place search by <a href=\"https://open-meteo.com/\">Open-Meteo.com</a>")
                font.family: popup.style.fontFamily
                font.pixelSize: popup.style.smallPixelSize
                color: popup.style.textMuted
                linkColor: popup.style.accent
                onLinkActivated: link => Qt.openUrlExternally(link)
            }
        }
    }
}
