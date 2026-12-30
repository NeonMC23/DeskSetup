// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import QtQuick.Layouts

import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

import "../../../../topbar" as TopBarShared
import "audio" as DFAudio
import "WeatherApi.js" as WeatherApi

PlasmoidItem {
    id: root

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.constraintHints: Plasmoid.CanFillArea

    // Authoritative popup lifecycle owned by PopupState; native popup hides
    // are synced synchronously through the popup's closed() signal instead of
    // delayed boolean mirrors.
    PopupState {
        id: popupState
    }

    readonly property bool calendarOpen: popupState.calendarOpen
    readonly property bool weatherOpen: popupState.weatherOpen

    readonly property bool showMedia: Plasmoid.configuration.showMedia
    readonly property bool weatherEnabled: Boolean(Plasmoid.configuration.weatherEnabled)
    readonly property int mediaMaxWidth: {
        const value = Number(Plasmoid.configuration.mediaMaxWidth);
        return Number.isFinite(value)
            ? Math.max(80, Math.min(320, Math.round(value)))
            : 190;
    }
    readonly property real compactMinimumWidth: leftVisualizer.implicitWidth + tokens.spacing
        + clock.implicitWidth
        + (root.weatherEnabled ? tokens.spacing + weatherModule.implicitWidth : 0)
        + tokens.spacing + rightVisualizer.implicitWidth
        + ((root.showMedia && media.hasSession) ? tokens.spacing + media.minimumWidth : 0)
    readonly property var legacyWeatherConfig: {
        try {
            const containment = Plasmoid.containment;
            if (!containment || !containment.applets) {
                return null;
            }
            const applets = containment.applets;
            for (let i = 0; i < applets.length; ++i) {
                const applet = applets[i];
                if (applet && String(applet.pluginName ?? "") === "org.darkforest.topbar.tray"
                    && applet.configuration) {
                    return applet.configuration;
                }
            }
        } catch (e) {
        }
        return null;
    }

    Layout.fillWidth: true
    Layout.fillHeight: true
    Layout.minimumWidth: Math.min(centerRow.implicitWidth, root.compactMinimumWidth)
    Layout.preferredWidth: centerRow.implicitWidth
    Layout.maximumWidth: centerRow.implicitWidth
    Layout.preferredHeight: tokens.barHeight
    Layout.alignment: Qt.AlignVCenter

    onWeatherEnabledChanged: {
        if (!root.weatherEnabled) {
            popupState.close(popupState.weatherKind);
        }
    }

    TopBarShared.TopBarStyle {
        id: tokens
        surfaceFactor: Math.max(0, Math.min(150, Plasmoid.configuration.surfaceIntensity)) / 100
    }

    DFAudio.AudioMonitor {
        id: audioMonitor
        active: root.visible
    }

    WeatherSource {
        id: weatherSource
        active: root.visible && root.weatherEnabled
        latitude: String(Plasmoid.configuration.weatherLatitude ?? "")
        longitude: String(Plasmoid.configuration.weatherLongitude ?? "")
        locationName: String(Plasmoid.configuration.weatherLocationName ?? "").trim()
        units: String(Plasmoid.configuration.weatherUnits ?? "metric")
        refreshIntervalMs: WeatherApi.refreshIntervalMs(Plasmoid.configuration.weatherRefreshMinutes)
        apiEndpoint: WeatherApi.defaultEndpoint
    }

    Item {
        anchors.fill: parent
        clip: true

        RowLayout {
            id: centerRow
            anchors.centerIn: parent
            width: Math.min(implicitWidth, parent.width)
            spacing: tokens.spacing

            // One shared PipeWire monitor feeds the mirrored 8-band stereo
            // groups; the left (MONOL) group sits immediately before MPRIS.
            MediaVisualizer {
                id: leftVisualizer
                style: tokens
                source: audioMonitor
                leftChannel: true
                active: audioMonitor.active
                Layout.minimumWidth: implicitWidth
                Layout.preferredWidth: implicitWidth
                Layout.maximumWidth: implicitWidth
                Layout.alignment: Qt.AlignVCenter
            }

            MediaModule {
                id: media
                style: tokens
                showProgress: Plasmoid.configuration.showProgress
                maxTextWidth: root.mediaMaxWidth
                visible: root.showMedia && (media.hasSession || media.animatedWidth > 0.5)
                Layout.minimumWidth: media.hasSession ? Math.min(media.implicitWidth, media.minimumWidth) : 0
                Layout.preferredWidth: media.animatedWidth
                Layout.maximumWidth: Math.max(media.animatedWidth, media.hasSession ? media.implicitWidth : 0)
            }

            ClockModule {
                id: clock
                style: tokens
                showDate: Plasmoid.configuration.clockShowDate
                showUtc: Plasmoid.configuration.clockShowUtc
                popupOpen: root.calendarOpen
                Layout.minimumWidth: implicitWidth
                Layout.preferredWidth: implicitWidth
                Layout.maximumWidth: implicitWidth
                onCalendarToggleRequested: root.toggleCalendar()
                onCalendarPressed: popupState.anchorPressed(popupState.calendarKind)
                onCalendarClicked: popupState.anchorClicked(popupState.calendarKind, root.weatherEnabled)
                onCalendarCanceled: popupState.anchorCanceled(popupState.calendarKind)
            }

            WeatherModule {
                id: weatherModule
                visible: root.weatherEnabled
                style: tokens
                source: weatherSource
                popupOpen: root.weatherOpen
                Layout.minimumWidth: implicitWidth
                Layout.preferredWidth: implicitWidth
                Layout.maximumWidth: implicitWidth
                Layout.alignment: Qt.AlignVCenter
                onClicked: root.toggleWeather()
                onPointerPressed: popupState.anchorPressed(popupState.weatherKind)
                onPointerClicked: popupState.anchorClicked(popupState.weatherKind, root.weatherEnabled)
                onPointerCanceled: popupState.anchorCanceled(popupState.weatherKind)
            }

            MediaVisualizer {
                id: rightVisualizer
                style: tokens
                source: audioMonitor
                leftChannel: false
                active: audioMonitor.active
                Layout.minimumWidth: implicitWidth
                Layout.preferredWidth: implicitWidth
                Layout.maximumWidth: implicitWidth
                Layout.alignment: Qt.AlignVCenter
            }
        }
    }

    function toggleCalendar() {
        popupState.toggle(popupState.calendarKind, root.weatherEnabled);
    }

    function toggleWeather() {
        popupState.toggle(popupState.weatherKind, root.weatherEnabled);
    }

    function closeWeather() {
        popupState.close(popupState.weatherKind);
    }

    function saveWeatherLocation(latitude, longitude, locationName) {
        return WeatherApi.applyLocationConfig(Plasmoid.configuration, latitude, longitude, locationName);
    }

    function clearWeatherLocation() {
        return WeatherApi.clearLocationConfig(Plasmoid.configuration);
    }

    function migrateLegacyWeather() {
        const legacy = root.legacyWeatherConfig;
        if (!legacy) {
            return false;
        }
        const result = WeatherApi.migrateLegacyWeatherConfig(Plasmoid.configuration, legacy);
        return result.migrated;
    }

    Component.onCompleted: Qt.callLater(root.migrateLegacyWeather)

    CalendarPopup {
        id: calendarPopup

        style: tokens
        anchorItem: clock
        appletInterface: root
        today: clock.now
        visible: root.calendarOpen
        deactivateGuard: popupState.calendarGuarded
        onActiveChanged: {
            if (active) {
                popupState.popupActivated(popupState.calendarKind);
            }
        }
        popupDirection: {
            switch (Plasmoid.location) {
            case PlasmaCore.Types.TopEdge:
                return Qt.BottomEdge;
            case PlasmaCore.Types.BottomEdge:
                return Qt.TopEdge;
            case PlasmaCore.Types.LeftEdge:
                return Qt.RightEdge;
            default:
                return Qt.LeftEdge;
            }
        }
        removeBorderStrategy: Plasmoid.location === PlasmaCore.Types.Floating
            ? PlasmaCore.AppletPopup.AtScreenEdges
            : PlasmaCore.AppletPopup.AtScreenEdges | PlasmaCore.AppletPopup.AtPanelEdges
        backgroundHints: (Plasmoid.containmentDisplayHints & PlasmaCore.Types.ContainmentPrefersOpaqueBackground)
            ? PlasmaCore.AppletPopup.SolidBackground
            : PlasmaCore.AppletPopup.StandardBackground
        onCloseRequested: popupState.close(popupState.calendarKind)
        onClosed: popupState.popupClosed(popupState.calendarKind, root.weatherEnabled)
    }

    WeatherPopup {
        id: weatherPopup
        objectName: "darkForestWeatherPopup"
        style: tokens
        source: weatherSource
        anchorItem: weatherModule
        appletInterface: root
        visible: root.weatherOpen && root.weatherEnabled
        deactivateGuard: popupState.weatherGuarded
        onActiveChanged: {
            if (active) {
                popupState.popupActivated(popupState.weatherKind);
            }
        }
        popupDirection: {
            switch (Plasmoid.location) {
            case PlasmaCore.Types.TopEdge:
                return Qt.BottomEdge;
            case PlasmaCore.Types.BottomEdge:
                return Qt.TopEdge;
            case PlasmaCore.Types.LeftEdge:
                return Qt.RightEdge;
            default:
                return Qt.LeftEdge;
            }
        }
        removeBorderStrategy: Plasmoid.location === PlasmaCore.Types.Floating
            ? PlasmaCore.AppletPopup.AtScreenEdges
            : PlasmaCore.AppletPopup.AtScreenEdges | PlasmaCore.AppletPopup.AtPanelEdges
        backgroundHints: (Plasmoid.containmentDisplayHints & PlasmaCore.Types.ContainmentPrefersOpaqueBackground)
            ? PlasmaCore.AppletPopup.SolidBackground
            : PlasmaCore.AppletPopup.StandardBackground
        onCloseRequested: popupState.close(popupState.weatherKind)
        onClosed: popupState.popupClosed(popupState.weatherKind, root.weatherEnabled)
        onLocationSaveRequested: (latitude, longitude, locationName) => {
            root.saveWeatherLocation(latitude, longitude, locationName);
        }
        onLocationClearRequested: {
            root.clearWeatherLocation();
        }
    }

    Connections {
        target: Plasmoid.containment
        function onAppletsChanged(): void {
            Qt.callLater(root.migrateLegacyWeather);
        }
    }
}
