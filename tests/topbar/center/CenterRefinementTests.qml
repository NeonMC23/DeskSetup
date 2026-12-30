// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import QtQuick.Window
import QtTest
import "../../../themes/dark-forest/plasma/topbar" as TopBarShared
import "../../../themes/dark-forest/plasma/plasmoids/org.darkforest.topbar.center/contents/ui" as Center

TestCase {
    id: testCase

    name: "CenterRefinementTests"
    when: windowShown

    property int passed: 0
    property int failed: 0

    function check(condition, label) {
        if (condition) {
            passed += 1;
        } else {
            failed += 1;
            console.log("FAIL: " + label);
        }
    }

    function findChildByObjectName(item, objectName) {
        if (!item) return null;
        if (item.objectName === objectName) return item;
        var children = item.children || [];
        for (var i = 0; i < children.length; ++i) {
            var found = findChildByObjectName(children[i], objectName);
            if (found) return found;
        }
        return null;
    }

    TopBarShared.TopBarStyle {
        id: realTokens
    }

    QtObject {
        id: mockStyle
        property color progressColor: Qt.rgba(0.54, 0.58, 0.49, 0.86)
        property color textPrimary: Qt.rgba(0.77, 0.78, 0.73, 1)
        property color textSecondary: Qt.rgba(0.60, 0.61, 0.57, 0.64)
        property color textMuted: Qt.rgba(0.60, 0.61, 0.57, 0.40)
        property color accent: Qt.rgba(0.54, 0.58, 0.49, 1)
        property color accentSoft: Qt.rgba(0.54, 0.58, 0.49, 0.16)
        property color moduleColor: Qt.rgba(0.10, 0.12, 0.10, 0.05)
        property color moduleHoverColor: Qt.rgba(0.18, 0.20, 0.18, 0.14)
        property color moduleBorderColor: Qt.rgba(1, 1, 1, 0.08)
        property color popupInnerBorderColor: Qt.rgba(0.54, 0.58, 0.49, 0.20)
        property color trackColor: Qt.rgba(0.60, 0.61, 0.57, 0.16)
        property int iconSize: 15
        property int bodyPixelSize: 12
        property int smallPixelSize: 10
        property int clockPixelSize: 13
        property int moduleHeight: 24
        property int moduleRadius: 8
        property int duration: 150
        property int motionFast: 110
        property int motionContent: 190
        property int motionSpatial: 220
        property int popupStateDuration: 180
        property int motionWaveHeight: 70
        property int motionWaveOpacity: 120
        property int motionProgress: 240
        property int motionEaseOut: Easing.OutCubic
        property int motionEaseInOut: Easing.InOutCubic
        property bool reduceMotion: false
        property string fontFamily: "Sans Serif"
        function withAlpha(c, a) { return Qt.rgba(c.r, c.g, c.b, a); }
    }

    QtObject {
        id: mockAudio
        property double left0: 0.10
        property double left1: 0.20
        property double left2: 0.30
        property double left3: 0.40
        property double left4: 0.50
        property double left5: 0.60
        property double left6: 0.70
        property double left7: 0.80
        property double right0: 0.10
        property double right1: 0.20
        property double right2: 0.30
        property double right3: 0.40
        property double right4: 0.50
        property double right5: 0.60
        property double right6: 0.70
        property double right7: 0.80
    }

    QtObject {
        id: mockWeather
        property string state: "ready"
        property string units: "metric"
        property string locationName: ""
        property double lastSuccessMs: 0
        property string lastError: ""
        property int dataRevision: 0
        property QtObject data: QtObject {
            property QtObject current: QtObject {
                property double temperatureC: 10
                property int weatherCode: 1
                property bool isDay: true
            }
            property var daily: []
        }
        function errorMessage(code) { return ""; }
    }

    Window {
        id: host
        width: 500
        height: 120
        visible: true
        color: "transparent"

        Center.MediaVisualizer {
            id: leftVisualizer
            x: 10
            y: 10
            style: mockStyle
            source: mockAudio
            leftChannel: true
            active: true
        }

        Center.MediaVisualizer {
            id: rightVisualizer
            x: 80
            y: 10
            style: mockStyle
            source: mockAudio
            leftChannel: false
            active: true
        }

        Center.WeatherModule {
            id: weatherModule
            x: 10
            y: 60
            style: mockStyle
            source: mockWeather
        }

        Center.ClockModule {
            id: clockModule
            x: 100
            y: 60
            style: mockStyle
            showDate: true
            showUtc: false
        }
    }

    function test_01_visualizer_ten_symmetric_bars() {
        check(leftVisualizer.barCount === 10, "MONOL renders 10 bars");
        check(rightVisualizer.barCount === 10, "MONOR renders 10 bars");
        check(leftVisualizer.barCount === rightVisualizer.barCount, "both visualizers share bar count");
        check(leftVisualizer.bandsPerChannel === 8, "DFAudio band count remains eight");
        check(leftVisualizer.contentWidth === 39, "ten-bar content width preserves 3 px bars and 1 px gaps");
        check(leftVisualizer.contentWidth === rightVisualizer.contentWidth, "both visualizer widths match");
        check(leftVisualizer.implicitHeight === 22, "visualizer height unchanged");
        check(leftVisualizer.maxHeight === 19 && leftVisualizer.idleHeight === 2, "bar height bounds refined");
        check(leftVisualizer.maxHeight <= leftVisualizer.implicitHeight - 2, "bars remain centered without clipping");
        check(leftVisualizer.maxHeight / 16 >= 1.15 && leftVisualizer.maxHeight / 16 <= 1.20,
            "active amplitude increased by approximately 15-20%");
        check(leftVisualizer.maxHeight === rightVisualizer.maxHeight, "both visualizers share amplitude");
        check(leftVisualizer.idleHeight === 2, "idle bar stays subtle at 2 px");

        for (var i = 0; i < leftVisualizer.barCount; ++i) {
            var leftLevel = leftVisualizer.bandLevel(i);
            var mirroredLevel = rightVisualizer.bandLevel(leftVisualizer.barCount - 1 - i);
            check(Math.abs(leftLevel - mirroredLevel) < 0.0001,
                "mirrored bar level symmetry at index " + i);
        }
        // Left spans low -> high with linear interpolation across the eight
        // original bands; right mirrors the same band mapping.
        check(Math.abs(leftVisualizer.bandLevel(0) - mockAudio.left0) < 0.0001,
            "leftmost MONOL bar maps band 0");
        check(Math.abs(leftVisualizer.bandLevel(9) - mockAudio.left7) < 0.0001,
            "innermost MONOL bar maps band 7");
        var expectedSecond = mockAudio.left0 + (mockAudio.left1 - mockAudio.left0) * (7.0 / 9.0);
        check(Math.abs(leftVisualizer.bandLevel(1) - expectedSecond) < 0.0001,
            "second MONOL bar interpolates bands 0-1");
        check(Math.abs(rightVisualizer.bandLevel(0) - mockAudio.right7) < 0.0001,
            "leftmost MONOR bar maps band 7");
        check(Math.abs(rightVisualizer.bandLevel(9) - mockAudio.right0) < 0.0001,
            "rightmost MONOR bar maps band 0");

        // Reactivity and symmetry follow live source property updates.
        mockAudio.left0 = 0.95;
        mockAudio.right0 = 0.95;
        wait(20);
        check(Math.abs(leftVisualizer.bandLevel(0) - 0.95) < 0.0001,
            "MONOL bar reacts to source level changes");
        check(Math.abs(rightVisualizer.bandLevel(9) - 0.95) < 0.0001,
            "MONOR mirrored bar reacts to source level changes");
        mockAudio.left0 = 0.10;
        mockAudio.right0 = 0.10;
        wait(20);
    }

    function test_02_weather_tighter_icon_temperature_spacing() {
        var content = findChildByObjectName(weatherModule, "darkForestWeatherContent");
        var icon = findChildByObjectName(weatherModule, "darkForestWeatherIcon");
        var temperature = findChildByObjectName(weatherModule, "darkForestWeatherTemperature");
        check(content !== null && icon !== null && temperature !== null, "weather children resolved");
        check(weatherModule.contentGap === 2, "weather icon-temperature gap reduced to 2 px");
        check(content.spacing === 2, "weather row uses reduced gap");
        check(weatherModule.temperatureWidth === 24, "weather temperature slot tightened without changing typography");
        check(weatherModule.implicitWidth === 57, "weather module width follows tightened layout");
        check(weatherModule.width === 57, "weather module rendered width matches");
        check(weatherModule.height === mockStyle.moduleHeight, "weather module height unchanged");
        check(icon.width === mockStyle.iconSize && icon.height === mockStyle.iconSize, "weather icon size unchanged");
        check(temperature.font.pixelSize === mockStyle.bodyPixelSize, "weather temperature typography unchanged");
        var iconCenter = icon.y + icon.height / 2;
        var tempCenter = temperature.y + temperature.height / 2;
        check(Math.abs(iconCenter - tempCenter) <= 1.0, "weather icon and temperature remain vertically aligned");
        check(Math.abs((temperature.x - (icon.x + icon.width)) - 2.0) <= 0.5, "horizontal gap is exactly contentGap");
        check(temperature.implicitWidth <= temperature.width, "positive two-digit temperature fits slot");
        mockWeather.data.current.temperatureC = -20;
        mockWeather.dataRevision += 1;
        mockWeather.dataRevisionChanged();
        wait(30);
        check(temperature.text === "-20°", "negative temperature text updates");
        check(temperature.implicitWidth <= temperature.width, "negative temperature fits slot");
    }

    function test_03_motion_tokens_and_reduced_motion() {
        check(realTokens.duration === 150, "hover/focus duration token");
        check(realTokens.motionFast === 110, "micro state motion token");
        check(realTokens.motionContent === 190, "content replacement motion token");
        check(realTokens.motionSpatial === 220, "spatial/width motion token");
        check(realTokens.popupStateDuration === 180, "popup content motion token");
        check(realTokens.motionProgress === 240, "progress catch-up motion token");
        check(realTokens.motionWaveHeight === 70, "waveform height motion token");
        check(realTokens.motionWaveOpacity === 120, "waveform opacity motion token");
        check(realTokens.motionEaseOut === Easing.OutCubic, "standard ease-out token");
        check(realTokens.motionEaseInOut === Easing.InOutCubic, "spatial ease-in-out token");
        check(realTokens.reduceMotion === false, "reduced motion defaults off in normal environment");

        realTokens.reduceMotion = true;
        wait(5);
        check(realTokens.duration === 0, "reduced motion disables hover/focus animation");
        check(realTokens.motionFast === 0, "reduced motion disables micro motion");
        check(realTokens.motionContent === 0, "reduced motion disables content motion");
        check(realTokens.motionSpatial === 0, "reduced motion disables spatial motion");
        check(realTokens.popupStateDuration === 0, "reduced motion disables popup content motion");
        check(realTokens.motionProgress === 0, "reduced motion disables progress catch-up");
        check(realTokens.motionWaveHeight === 0, "reduced motion disables waveform height tween");
        check(realTokens.motionWaveOpacity === 0, "reduced motion disables waveform opacity tween");
        realTokens.reduceMotion = false;
        wait(5);
        check(realTokens.duration === 150 && realTokens.motionContent === 190,
            "motion tokens restore after reduced motion override");
    }

    function test_04_weather_refresh_does_not_animate_unchanged_data() {
        var content = findChildByObjectName(weatherModule, "darkForestWeatherContent");
        check(content !== null, "weather content resolved");
        content.opacity = 1;
        // Refresh with identical displayed information must not restart the fade.
        mockWeather.dataRevision += 1;
        mockWeather.dataRevisionChanged();
        wait(30);
        check(content.opacity === 1, "unchanged weather refresh keeps stable opacity");
        check(weatherModule.lastWeatherSignature === weatherModule.weatherSignature,
            "unchanged weather signature retained");

        mockWeather.data.current.temperatureC = 17;
        mockWeather.dataRevision += 1;
        mockWeather.dataRevisionChanged();
        check(content.opacity < 1, "changed weather information starts content reveal");
        check(weatherModule.lastWeatherSignature === weatherModule.weatherSignature,
            "changed weather signature recorded");
        wait(weatherModule.contentMotionDuration + 50);
        check(Math.abs(content.opacity - 1) < 0.001, "weather content reveal settles to opaque");

        // Reduced motion mode updates the values without a fade.
        mockStyle.reduceMotion = true;
        content.opacity = 1;
        mockWeather.data.current.temperatureC = 21;
        mockWeather.dataRevision += 1;
        mockWeather.dataRevisionChanged();
        wait(10);
        check(content.opacity === 1, "reduced motion weather update is immediate");
        mockStyle.reduceMotion = false;
        wait(10);
    }

    function test_05_clock_time_updates_stable_date_motion() {
        clockModule.now = new Date(2026, 11, 31, 12, 0, 0);
        wait(clockModule.dateMotionDuration + 30);
        clockModule.dateReveal = 1;
        var originalTime = clockModule.timeText;
        var originalDate = clockModule.dateText;
        clockModule.now = new Date(2026, 11, 31, 12, 1, 0);
        wait(20);
        check(clockModule.timeText !== originalTime, "time text updates");
        check(clockModule.dateText === originalDate, "date text stable within day");
        check(clockModule.dateReveal === 1, "time changes do not animate clock");

        clockModule.now = new Date(2027, 0, 1, 12, 0, 0);
        check(clockModule.dateReveal < 1, "date rollover starts restrained reveal");
        wait(clockModule.dateMotionDuration + 50);
        check(Math.abs(clockModule.dateReveal - 1) < 0.001, "date reveal settles");

        mockStyle.reduceMotion = true;
        clockModule.dateReveal = 1;
        clockModule.now = new Date(2027, 0, 2, 12, 0, 0);
        wait(10);
        check(clockModule.dateReveal === 1, "reduced motion date update is immediate");
        mockStyle.reduceMotion = false;
        wait(10);
    }

    function test_99_clean_summary() {
        check(passed > 0 && failed === 0, "center refinement assertions completed");
        console.log("CENTER_REFINEMENT_TESTS passed=" + passed + " failed=" + failed);
    }
}
