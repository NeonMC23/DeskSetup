// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick

import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore

import "WeatherApi.js" as WeatherApi

PlasmaCore.ToolTipArea {
    id: module

    required property QtObject style
    required property QtObject source
    property bool popupOpen: false
    property bool loading: source ? (source.state === "loading" || source.state === "idle") : false

    // clicked() is the keyboard/accessibility activation path; pointer
    // signals let the center popup owner track press intent across the
    // native popup deactivate/hide cycle.
    signal clicked()
    signal pointerPressed()
    signal pointerClicked()
    signal pointerCanceled()

    readonly property bool ready: source !== null && source.state === "ready"
        && source.data !== null && source.data !== undefined
        && source.data.current !== null && source.data.current !== undefined
    readonly property real iconSize: style.iconSize
    // Keep the temperature tucked close to the weather icon while retaining
    // right-aligned temperature text for stable digit updates.
    readonly property real contentGap: 2
    readonly property real temperatureWidth: 24
    readonly property real horizontalPadding: 8
    readonly property var currentData: ready ? source.data.current : null
    readonly property var weatherInfo: (ready && currentData !== null)
        ? WeatherApi.weatherInfo(currentData.weatherCode, currentData.isDay)
        : { icon: "weather-none-available-symbolic", condition: "" }

    readonly property string iconName: (ready && weatherInfo) ? weatherInfo.icon : "weather-none-available-symbolic"
    readonly property string temperatureText: (ready && currentData !== null)
        ? WeatherApi.formatTemperatureShort(currentData.temperatureC, source.units)
        : "—"
    readonly property color contentColor: ready ? style.textPrimary : style.textMuted
    readonly property real contentOpacity: ready ? 1 : (loading ? 0.55 : 0.7)
    readonly property bool motionEnabled: !(style && style.reduceMotion === true)
    readonly property int contentMotionDuration: style && style.motionContent !== undefined ? style.motionContent : 190
    readonly property int motionEaseOut: style && style.motionEaseOut !== undefined ? style.motionEaseOut : Easing.OutCubic
    readonly property string weatherSignature: iconName + "|" + temperatureText + "|" + weatherInfo.condition + "|" + (source ? String(source.state) : "")
    property string lastWeatherSignature: ""

    function refreshContentMotion() {
        const signature = module.weatherSignature;
        if (signature === module.lastWeatherSignature) {
            return;
        }
        module.lastWeatherSignature = signature;
        if (!module.motionEnabled) {
            contentRow.opacity = 1;
            return;
        }
        contentRow.opacity = 0.55;
        dataFadeIn.restart();
    }

    onWeatherSignatureChanged: {
        if (module.lastWeatherSignature.length > 0) {
            module.refreshContentMotion();
        }
    }

    Component.onCompleted: {
        module.lastWeatherSignature = module.weatherSignature;
    }

    // Persistent weather frame: always visible using shared accent/popup
    // tokens. Interaction enhances the same frame; keyboard focus adds a
    // stronger 2 px accent ring distinct from the 1 px idle outline.
    readonly property bool hovered: mouseArea.containsMouse
    readonly property bool pressed: mouseArea.pressed
    readonly property color frameFillColor: pressed
        ? style.withAlpha(style.accent, 0.16)
        : ((hovered || popupOpen) ? style.withAlpha(style.accent, 0.115) : style.withAlpha(style.accent, 0.06))
    readonly property color frameBorderColor: activeFocus
        ? style.accent
        : (pressed
            ? style.withAlpha(style.accent, 0.68)
            : ((hovered || popupOpen) ? style.withAlpha(style.accent, 0.48) : style.popupInnerBorderColor))
    readonly property int frameBorderWidth: activeFocus ? 2 : 1

    readonly property string tooltipTitle: source !== null && source.locationName.length > 0
        ? i18nc("@info:tooltip", "Weather · %1", source.locationName)
        : i18nc("@info:tooltip", "Weather")

    readonly property string tooltipText: {
        if (!source) {
            return i18nc("@info:tooltip", "Weather unavailable");
        }
        switch (source.state) {
        case "ready": {
            const cur = module.currentData;
            const info = module.weatherInfo;
            if (cur === null) {
                return i18nc("@info:tooltip", "Loading weather…");
            }
            const lines = [
                info.condition + " · " + WeatherApi.formatTemperatureWithUnit(cur.temperatureC, source.units)
            ];
            if (source.data.daily && source.data.daily.length > 0) {
                const day = source.data.daily[0];
                lines.push(i18nc("@info:tooltip", "H %1 · L %2 · Precip %3",
                    WeatherApi.formatTemperatureWithUnit(day.maxC, source.units),
                    WeatherApi.formatTemperatureWithUnit(day.minC, source.units),
                    WeatherApi.formatPrecipProbability(day.precipitationProbability)));
            }
            if (source.lastSuccessMs > 0) {
                lines.push(i18nc("@info:tooltip", "Updated %1", Qt.formatTime(new Date(source.lastSuccessMs), "HH:mm")));
            }
            lines.push(i18nc("@info:credit", "Weather data by Open-Meteo.com"));
            return lines.join("\n");
        }
        case "loading":
        case "idle":
            return i18nc("@info:tooltip", "Loading weather…");
        case "stale":
            return source.lastSuccessMs > 0
                ? i18nc("@info:tooltip", "Weather data is stale · Last update %1 · Retrying automatically",
                    Qt.formatTime(new Date(source.lastSuccessMs), "HH:mm"))
                : i18nc("@info:tooltip", "Weather data is stale · Retrying automatically");
        case "unconfigured":
            return i18nc("@info:tooltip", "Weather location not configured");
        default:
            return i18nc("@info:tooltip", "Weather unavailable · %1", source.errorMessage(source.lastError));
        }
    }

    readonly property string accessibleName: {
        if (ready && currentData !== null && weatherInfo) {
            return i18nc("@info:accessibility", "Weather: %1, %2",
                weatherInfo.condition,
                WeatherApi.formatTemperatureWithUnit(currentData.temperatureC, source.units));
        }
        return i18nc("@info:accessibility", "Weather: %1", tooltipText);
    }

    // Tooltips must not linger over or intercept the open weather popup.
    active: !popupOpen
    interactive: false
    hideOnClick: true
    mainText: module.tooltipTitle
    subText: module.tooltipText
    textFormat: Text.PlainText

    objectName: "darkForestWeatherModule"
    implicitWidth: horizontalPadding * 2 + iconSize + contentGap + temperatureWidth
    implicitHeight: style.moduleHeight
    width: implicitWidth
    height: implicitHeight
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: module.accessibleName
    Accessible.description: module.tooltipText
    Accessible.onPressAction: module.clicked()

    Keys.onPressed: event => {
        switch (event.key) {
        case Qt.Key_Space:
        case Qt.Key_Return:
        case Qt.Key_Enter:
        case Qt.Key_Select:
            module.clicked();
            event.accepted = true;
            break;
        }
    }

    Rectangle {
        id: frameSurface
        objectName: "darkForestWeatherSurface"
        anchors.fill: parent
        radius: module.style.moduleRadius
        color: module.frameFillColor
        border.width: module.frameBorderWidth
        border.color: module.frameBorderColor
        Behavior on color {
            ColorAnimation { duration: module.style.duration; easing.type: module.motionEaseOut }
        }
        Behavior on border.color {
            ColorAnimation { duration: module.style.duration; easing.type: module.motionEaseOut }
        }
    }

    Row {
        id: contentRow
        objectName: "darkForestWeatherContent"
        anchors.centerIn: parent
        spacing: module.contentGap

        Kirigami.Icon {
            id: conditionIcon
            objectName: "darkForestWeatherIcon"
            width: module.iconSize
            height: module.iconSize
            anchors.verticalCenter: parent.verticalCenter
            source: module.iconName
            color: module.contentColor
            opacity: module.contentOpacity
            Behavior on opacity {
                NumberAnimation { duration: module.contentMotionDuration; easing.type: module.motionEaseOut }
            }
            Behavior on color {
                ColorAnimation { duration: module.style.duration; easing.type: module.motionEaseOut }
            }
        }

        Text {
            id: temperatureText
            objectName: "darkForestWeatherTemperature"
            width: module.temperatureWidth
            anchors.verticalCenter: parent.verticalCenter
            horizontalAlignment: Text.AlignRight
            verticalAlignment: Text.AlignVCenter
            text: module.temperatureText
            textFormat: Text.PlainText
            font.family: module.style.fontFamily
            font.pixelSize: module.style.bodyPixelSize
            font.weight: Font.DemiBold
            color: module.contentColor
            opacity: module.contentOpacity
            Behavior on opacity {
                NumberAnimation { duration: module.contentMotionDuration; easing.type: module.motionEaseOut }
            }
            Behavior on color {
                ColorAnimation { duration: module.style.duration; easing.type: module.motionEaseOut }
            }
        }
    }

    Connections {
        target: module.source
        function onDataRevisionChanged(): void {
            module.refreshContentMotion();
        }
    }

    NumberAnimation {
        id: dataFadeIn
        target: contentRow
        property: "opacity"
        to: 1
        duration: module.contentMotionDuration
        easing.type: module.motionEaseOut
    }

    MouseArea {
        id: mouseArea
        objectName: "darkForestWeatherClickArea"
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton
        onPressed: mouse => {
            if (mouse.button === Qt.LeftButton) {
                module.pointerPressed();
            }
        }
        onClicked: mouse => {
            if (mouse.button === Qt.LeftButton) {
                // Pointer activation must not steal keyboard focus: the 2 px
                // accent ring is reserved for keyboard focus.
                module.pointerClicked();
            }
        }
        onCanceled: module.pointerCanceled()
    }
}
