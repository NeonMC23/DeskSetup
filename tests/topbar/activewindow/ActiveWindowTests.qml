// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick
import QtQuick.Window
import QtTest
import org.kde.taskmanager as TaskManager
import "../../../themes/dark-forest/plasma/topbar" as TopBarShared
import "../../../themes/dark-forest/plasma/plasmoids/org.darkforest.topbar.activewindow/contents/ui" as ActiveWindow

TestCase {
    id: testCase

    name: "ActiveWindowTests"
    when: windowShown

    property int activateCount: 0
    property var currentIndex: null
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

    function makeWindow(options) {
        var values = {};
        if (options.appName !== undefined) values[TaskManager.AbstractTasksModel.AppName] = options.appName;
        if (options.genericName !== undefined) values[TaskManager.AbstractTasksModel.GenericName] = options.genericName;
        if (options.appId !== undefined) values[TaskManager.AbstractTasksModel.AppId] = options.appId;
        if (options.windowTitle !== undefined) values[Qt.DisplayRole] = options.windowTitle;
        if (options.decoration !== undefined) values[Qt.DecorationRole] = options.decoration;
        if (options.isMinimized !== undefined) values[TaskManager.AbstractTasksModel.IsMinimized] = options.isMinimized;
        if (options.isWindow !== undefined) values[TaskManager.AbstractTasksModel.IsWindow] = options.isWindow;
        if (options.isLauncher !== undefined) values[TaskManager.AbstractTasksModel.IsLauncher] = options.isLauncher;
        if (options.isStartup !== undefined) values[TaskManager.AbstractTasksModel.IsStartup] = options.isStartup;
        return { valid: true, values: values };
    }

    function makeInvalidWindow(options) {
        var index = makeWindow(options || {});
        index.valid = false;
        return index;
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

    function resetMock() {
        mockModel.activeTask = null;
        currentIndex = null;
        activateCount = 0;
        indicator.width = 300;
        if (mouseArea) {
            mouseArea.focus = false;
        }
    }

    QtObject {
        id: alternateStyle
        property real barHeight: 32
        property real moduleHeight: 24
        property real moduleRadius: 8
        property int iconSize: 15
        property int smallPixelSize: 10
        property int spacing: 6
        property int innerSpacing: 4
        property int duration: 0
        property int motionFast: 0
        property int motionContent: 0
        property int motionSpatial: 0
        property int popupStateDuration: 0
        property int motionWaveHeight: 0
        property int motionWaveOpacity: 0
        property int motionProgress: 0
        property int motionEaseOut: Easing.OutCubic
        property int motionEaseInOut: Easing.InOutCubic
        property bool reduceMotion: false
        property string fontFamily: "Sans Serif"
        property int bodyPixelSize: 12
        property color moduleColor: Qt.rgba(0.10, 0.12, 0.10, 0.56)
        property color moduleHoverColor: Qt.rgba(0.18, 0.20, 0.18, 0.66)
        property color moduleBorderColor: Qt.rgba(1, 1, 1, 0.08)
        property color pressedColor: Qt.rgba(0.24, 0.26, 0.24, 0.74)
        property color accent: Qt.rgba(0.54, 0.58, 0.49, 1)
        property color textPrimary: Qt.rgba(0.77, 0.78, 0.73, 1)
        property color textSecondary: Qt.rgba(0.60, 0.61, 0.57, 1)
        property color trackColor: Qt.rgba(0.60, 0.61, 0.57, 0.16)
        function withAlpha(c, a) { return Qt.rgba(c.r, c.g, c.b, a); }
    }

    TopBarShared.TopBarStyle {
        id: tokens
    }

    QtObject {
        id: mockModel
        property var activeTask: null
        signal dataChanged(var topLeft, var bottomRight, var roles)
        signal rowsInserted(var parent, int first, int last)
        signal rowsRemoved(var parent, int first, int last)
        signal modelReset()
        signal layoutChanged(var parents, var hint)

        function data(index, role) {
            if (!index || !index.values) return undefined;
            return index.values[role];
        }
    }

    ActiveWindow.ActiveWindowModel {
        id: controller
        tasksModel: mockModel
    }

    Window {
        id: host
        width: 720
        height: 80
        visible: true
        color: "transparent"

        ActiveWindow.ActiveWindowIndicator {
            id: indicator
            x: 10
            y: 10
            width: 300
            height: tokens.barHeight
            style: tokens
            maxWidth: 260
            hasActiveWindow: controller.hasActiveWindow
            appName: controller.appName
            genericName: controller.genericName
            appId: controller.appId
            windowTitle: controller.windowTitle
            decoration: controller.decoration
            isMinimized: controller.isMinimized
            onActivateRequested: testCase.activateCount += 1
        }

        ActiveWindow.ActiveWindowIndicator {
            id: alternateIndicator
            x: 400
            y: 10
            width: 220
            height: 32
            style: alternateStyle
            hasActiveWindow: true
            appName: "Theme Test"
            windowTitle: "Window"
            maxWidth: 220
        }

        ActiveWindow.ActiveWindowIndicator {
            id: defaultIndicator
            visible: false
            style: tokens
            hasActiveWindow: true
            appName: "Default"
            windowTitle: "Default Width"
        }
    }

    readonly property var surfaceRect: findChildByObjectName(indicator, "activeWindowSurface")
    readonly property var primaryLabel: findChildByObjectName(indicator, "activeWindowPrimaryText")
    readonly property var secondaryLabel: findChildByObjectName(indicator, "activeWindowSecondaryText")
    readonly property var iconItem: findChildByObjectName(indicator, "activeWindowIcon")
    readonly property var mouseArea: findChildByObjectName(indicator, "activeWindowMouseArea")
    readonly property var indicatorMouseArea: findChildByObjectName(indicator, "activeWindowMouseArea")

    Component.onCompleted: {
        // Resolve object references after the component tree is constructed.
        resetMock();
    }

    function test_01_active_window_identity_and_changes() {
        resetMock();
        mockModel.activeTask = makeWindow({
            appName: "Firefox",
            appId: "firefox",
            windowTitle: "Mozilla Firefox",
            decoration: "firefox"
        });
        currentIndex = mockModel.activeTask;
        check(controller.hasActiveWindow, "Firefox becomes active");
        check(controller.appName === "Firefox", "application name resolved");
        check(controller.windowTitle === "Mozilla Firefox", "window title resolved");
        check(controller.decoration === "firefox", "decoration/icon resolved");
        check(indicator.primaryText === "Firefox", "indicator shows application name");
        check(indicator.secondaryText === "Mozilla Firefox", "indicator shows window title");
        check(indicator.iconSource === "firefox", "indicator resolves application icon");
        check(indicator.visible, "indicator visible with active window");

        mockModel.activeTask = makeWindow({
            appName: "Spotify",
            appId: "spotify",
            windowTitle: "Track — Artist",
            decoration: "spotify",
            isMinimized: false
        });
        currentIndex = mockModel.activeTask;
        check(controller.appName === "Spotify", "active window change updates app name");
        check(controller.windowTitle === "Track — Artist", "active window change updates title");
        check(controller.decoration === "spotify", "active window change updates icon");
        check(indicator.primaryText === "Spotify", "indicator follows application change");
        check(indicator.secondaryText === "Track — Artist", "indicator follows title change");

        var mutable = makeWindow({
            appName: "Kate",
            appId: "org.kde.kate",
            windowTitle: "old.txt — Kate",
            decoration: "kate"
        });
        mockModel.activeTask = mutable;
        check(controller.windowTitle === "old.txt — Kate", "Kate window active");
        mutable.values[Qt.DisplayRole] = "new.txt — Kate";
        mockModel.dataChanged(mutable, mutable, [Qt.DisplayRole]);
        check(controller.windowTitle === "new.txt — Kate", "dataChanged refreshes title");
        check(indicator.secondaryText === "new.txt — Kate", "indicator refreshes on dataChanged");
    }

    function test_02_identity_fallbacks_and_missing_metadata() {
        resetMock();
        alternateStyle.duration = 0;
        mockModel.activeTask = makeWindow({
            appName: "",
            genericName: "Text Editor",
            appId: "",
            windowTitle: "notes.txt",
            decoration: ""
        });
        check(controller.hasActiveWindow, "window with missing appName remains active");
        check(indicator.primaryText === "Text Editor", "genericName fallback identity");
        check(indicator.secondaryText === "notes.txt", "title still shown as secondary");
        check(!indicator.hasUsableIcon, "empty string icon is unusable");
        check(indicator.iconSource === indicator.fallbackIconName, "unusable icon falls back");

        mockModel.activeTask = makeWindow({
            appName: "",
            genericName: "",
            appId: "org.kde.dolphin",
            windowTitle: "Home",
            decoration: null
        });
        check(indicator.primaryText === "Dolphin", "appId fallback displays readable identity");
        check(indicator.secondaryText === "Home", "title shown with appId fallback");
        check(indicator.iconSource === indicator.fallbackIconName, "null icon falls back");

        mockModel.activeTask = makeWindow({
            appName: "",
            genericName: "",
            appId: "",
            windowTitle: "Untitled",
            decoration: undefined
        });
        check(indicator.primaryText === "Untitled", "title fallback when application metadata missing");
        check(indicator.secondaryText === "", "no duplicate title when only title exists");
        check(indicator.iconSource === indicator.fallbackIconName, "missing icon falls back");

        mockModel.activeTask = makeWindow({
            appName: "",
            genericName: "",
            appId: "",
            windowTitle: "",
            decoration: null
        });
        check(controller.hasActiveWindow, "valid window with entirely missing metadata still exists");
        check(indicator.primaryText === "Active window", "fallback label for missing metadata");
        check(indicator.secondaryText === "", "no secondary title for missing metadata");
        check(indicator.accessibleText === "Active window", "accessible fallback label");
        check(indicator.visible, "indicator remains visible for fallback metadata");

        mockModel.activeTask = makeWindow({
            appName: "Firefox",
            windowTitle: "Firefox",
            decoration: "firefox"
        });
        check(indicator.primaryText === "Firefox", "duplicate title uses application name");
        check(indicator.secondaryText === "", "title equal to application name is suppressed");
    }

    function test_03_rapid_window_switching() {
        resetMock();
        for (var i = 0; i < 120; ++i) {
            mockModel.activeTask = makeWindow({
                appName: "App " + i,
                windowTitle: "Title " + i,
                appId: "app" + i,
                decoration: "icon" + i
            });
        }
        mockModel.activeTask = makeWindow({
            appName: "Final App",
            windowTitle: "Final Title",
            appId: "final",
            decoration: "final-icon"
        });
        wait(1);
        check(controller.hasActiveWindow, "rapid switching ends with active window");
        check(controller.appName === "Final App", "rapid switching final app name");
        check(controller.windowTitle === "Final Title", "rapid switching final title");
        check(indicator.primaryText === "Final App", "indicator final primary text");
        check(indicator.secondaryText === "Final Title", "indicator final secondary text");
        check(indicator.iconSource === "final-icon", "indicator final icon");
    }

    function test_04_disappearance_desktop_transitions_and_minimized() {
        resetMock();
        mockModel.activeTask = makeWindow({
            appName: "Firefox",
            windowTitle: "Window",
            decoration: "firefox"
        });
        check(indicator.visible, "indicator visible before disappearance");

        mockModel.activeTask = null;
        check(!controller.hasActiveWindow, "null active window clears controller");
        check(controller.appName === "" && controller.windowTitle === "", "null active window clears metadata");
        check(!indicator.visible, "indicator hidden when no active window");
        check(indicator.preferredWidth === 0, "hidden indicator consumes no preferred width");
        check(indicator.minimumWidth === 0, "hidden indicator consumes no minimum width");

        mockModel.activeTask = makeInvalidWindow({ appName: "Stale", windowTitle: "Stale" });
        check(!controller.hasActiveWindow, "invalid active index is ignored safely");
        check(!indicator.visible, "invalid index keeps indicator hidden");

        mockModel.activeTask = makeWindow({
            appName: "Desktop Switch A",
            windowTitle: "Old Desktop",
            decoration: "a"
        });
        check(controller.appName === "Desktop Switch A", "window on initial desktop active");
        mockModel.activeTask = makeInvalidWindow({});
        check(!controller.hasActiveWindow, "desktop transition can clear active task safely");
        mockModel.activeTask = makeWindow({
            appName: "Desktop Switch B",
            windowTitle: "New Desktop",
            decoration: "b"
        });
        check(controller.appName === "Desktop Switch B", "new desktop active window appears");
        check(controller.windowTitle === "New Desktop", "new desktop title updates");
        check(indicator.visible, "indicator visible after desktop transition");

        mockModel.activeTask = makeWindow({
            appName: "Minimized App",
            windowTitle: "Restored Window",
            decoration: "min",
            isMinimized: true
        });
        check(controller.hasActiveWindow, "minimized window still produces active indicator");
        check(controller.isMinimized, "minimized state propagated");
        check(indicator.visible && indicator.primaryText === "Minimized App", "minimized app remains identifiable");
        check(indicator.accessibleText === "Minimized App — Restored Window", "minimized accessible text complete");

        mockModel.activeTask = makeWindow({
            appName: "Launcher",
            windowTitle: "Should Ignore",
            isLauncher: true
        });
        check(!controller.hasActiveWindow, "launcher entries are not treated as active windows");
    }

    function test_05_long_titles_and_constrained_geometry() {
        resetMock();
        mockModel.activeTask = makeWindow({
            appName: "A Very Long Application Name That Should Be Elided",
            appId: "long.app",
            windowTitle: "An Extremely Long Window Title With Many Words That Must Elide Gracefully",
            decoration: "long"
        });
        indicator.width = 300;
        wait(50);
        check(indicator.preferredWidth <= 260, "preferred width respects maxWidth");
        check(indicator.showSecondary, "title is shown when enough space exists");
        check(primaryLabel.elide === Text.ElideRight, "primary label elides right");
        check(secondaryLabel.elide === Text.ElideRight, "secondary label elides right");
        check(primaryLabel.width <= indicator.width, "primary label fits indicator width");
        check(secondaryLabel.width <= indicator.width, "secondary label fits indicator width");
        check(secondaryLabel.width < secondaryLabel.implicitWidth, "long secondary title is elided");
        check(primaryLabel.x + primaryLabel.width <= indicator.width, "primary text does not overflow");
        check(secondaryLabel.x + secondaryLabel.width <= indicator.width, "secondary text does not overflow");

        indicator.width = 120;
        wait(50);
        check(!indicator.showSecondary, "title hidden in constrained width");
        check(!secondaryLabel.visible, "secondary text hidden in constrained width");
        check(primaryLabel.elide === Text.ElideRight, "primary still elides in constrained width");
        check(primaryLabel.x + primaryLabel.width <= indicator.width, "primary fits constrained width");

        indicator.width = 80;
        wait(50);
        check(!indicator.showSecondary, "title remains hidden at minimum width");
        check(primaryLabel.width <= indicator.width, "primary text constrained at minimum width");
        check(primaryLabel.x + primaryLabel.width <= indicator.width, "no overflow at minimum width");

        indicator.maxWidth = 160;
        wait(50);
        check(indicator.preferredWidth <= 160, "configured maxWidth caps preferred width");
        indicator.maxWidth = 260;
    }

    function test_06_theme_tokens_and_interaction_states() {
        resetMock();
        alternateStyle.moduleColor = Qt.rgba(0.10, 0.12, 0.10, 0.56);
        alternateStyle.moduleHoverColor = Qt.rgba(0.18, 0.20, 0.18, 0.66);
        alternateStyle.accent = Qt.rgba(0.54, 0.58, 0.49, 1);
        wait(1);
        var alternateSurface = findChildByObjectName(alternateIndicator, "activeWindowSurface");
        check(alternateSurface !== null, "alternate theme surface exists");
        check(Qt.colorEqual(alternateSurface.color, alternateStyle.moduleColor), "surface uses provided theme token");
        alternateStyle.moduleColor = Qt.rgba(0.30, 0.20, 0.10, 0.50);
        wait(1);
        check(Qt.colorEqual(alternateSurface.color, alternateStyle.moduleColor), "surface updates when theme token changes");

        mockModel.activeTask = makeWindow({
            appName: "Interaction",
            windowTitle: "Window",
            decoration: "icon"
        });
        indicator.width = 260;
        wait(50);
        host.requestActivate();
        wait(30);
        indicatorMouseArea.focus = false;
        wait(tokens.duration + 30);
        check(Qt.colorEqual(surfaceRect.color, tokens.moduleColor), "idle surface uses moduleColor token");
        check(Qt.colorEqual(surfaceRect.border.color, tokens.moduleBorderColor), "idle border uses moduleBorderColor token");
        check(Qt.colorEqual(iconItem.color, tokens.textPrimary), "idle icon uses textPrimary token");

        mouseMove(indicator, 20, 16);
        wait(tokens.duration + 30);
        check(indicator.hovered, "pointer hover is tracked");
        check(Qt.colorEqual(surfaceRect.color, tokens.moduleHoverColor), "hover surface uses moduleHoverColor token");
        check(Qt.colorEqual(iconItem.color, tokens.accent), "hover icon uses accent token");

        mousePress(indicator, 20, 16, Qt.LeftButton, Qt.NoModifier, 10);
        wait(tokens.duration + 30);
        check(indicator.pressed, "pointer press state is tracked");
        check(Qt.colorEqual(surfaceRect.color, tokens.pressedColor), "pressed surface uses pressedColor token");
        mouseRelease(indicator, 20, 16, Qt.LeftButton, Qt.NoModifier, 10);
        wait(tokens.duration + 30);
        check(!indicator.pressed, "pointer release clears pressed state");
        check(testCase.activateCount === 1, "mouse activation emits activateRequested");

        mouseMove(host, 700, 70);
        wait(tokens.duration + 30);
        indicatorMouseArea.forceActiveFocus(Qt.TabFocusReason);
        wait(tokens.duration + 30);
        check(indicator.focused, "keyboard focus is tracked");
        check(Qt.colorEqual(surfaceRect.border.color, tokens.accent), "focus border uses accent token");
        keyClick(Qt.Key_Space, Qt.NoModifier, 10);
        wait(10);
        check(testCase.activateCount === 2, "keyboard activation emits activateRequested");
        indicatorMouseArea.focus = false;
    }

    function test_07_full_title_display_for_short_medium_and_long_titles() {
        resetMock();
        indicator.maxWidth = 480;
        check(defaultIndicator.maxWidth === 480, "default maxWidth allows additional title space");
        check(indicator.configuredMaxWidth === 480, "configured maxWidth uses expanded default");

        var mediumTitle = "Quarterly budget review and planning notes";
        var longTitle = "An extraordinarily long browser window title with many details that must elide gracefully without pushing neighbors";

        // Short title: must display completely even though its advance width
        // is below the old minimumSecondaryWidth threshold.
        mockModel.activeTask = makeWindow({
            appName: "Dolphin",
            appId: "org.kde.dolphin",
            windowTitle: "Home",
            decoration: "dolphin"
        });
        wait(30);
        indicator.width = indicator.preferredWidth;
        wait(30);
        check(indicator.fullContentFits, "short title fits naturally");
        check(indicator.showSecondary, "short title is shown");
        check(secondaryLabel.visible, "short title label visible");
        check(!secondaryLabel.truncated, "short title is not truncated");
        check(secondaryLabel.width + 1.5 >= secondaryLabel.implicitWidth, "short title gets full width");

        // Medium title: expands beyond the former 260 default and stays full.
        mockModel.activeTask = makeWindow({
            appName: "Kate",
            appId: "org.kde.kate",
            windowTitle: mediumTitle,
            decoration: "kate"
        });
        wait(30);
        indicator.width = indicator.preferredWidth;
        wait(30);
        check(indicator.preferredWidth > 260, "medium title uses available width beyond old default");
        check(indicator.preferredWidth <= 480, "medium title respects maxWidth");
        check(indicator.fullContentFits, "medium title fits naturally");
        check(indicator.showSecondary, "medium title is shown");
        check(!secondaryLabel.truncated, "medium title is not truncated");
        check(secondaryLabel.width + 1.5 >= secondaryLabel.implicitWidth, "medium title gets full width");
        check(primaryLabel.x + primaryLabel.width <= indicator.width, "medium primary stays inside");
        check(secondaryLabel.x + secondaryLabel.width <= indicator.width, "medium secondary stays inside");

        // Title changes on the same window update width/content bindings.
        var mutable = makeWindow({
            appName: "Kate",
            appId: "org.kde.kate",
            windowTitle: "notes.txt",
            decoration: "kate"
        });
        mockModel.activeTask = mutable;
        wait(30);
        var shortWidth = indicator.preferredWidth;
        check(indicator.secondaryText === "notes.txt", "title change baseline resolved");
        mutable.values[Qt.DisplayRole] = mediumTitle + " updated";
        mockModel.dataChanged(mutable, mutable, [Qt.DisplayRole]);
        wait(30);
        indicator.width = indicator.preferredWidth;
        wait(30);
        check(indicator.secondaryText === mediumTitle + " updated", "title change updates text");
        check(indicator.preferredWidth > shortWidth, "title change grows indicator width");
        check(!secondaryLabel.truncated, "updated medium title remains untruncated");

        // Application switches recompute width and full title display.
        mockModel.activeTask = makeWindow({
            appName: "Firefox",
            appId: "firefox",
            windowTitle: mediumTitle,
            decoration: "firefox"
        });
        wait(30);
        indicator.width = indicator.preferredWidth;
        wait(30);
        check(indicator.primaryText === "Firefox", "application switch updates primary label");
        check(!secondaryLabel.truncated, "medium title remains full after app switch");
        check(indicator.preferredWidth <= 480, "app switch width respects maxWidth");

        // Genuinely long titles cap at maxWidth and elide gracefully.
        mockModel.activeTask = makeWindow({
            appName: "Firefox",
            appId: "firefox",
            windowTitle: longTitle,
            decoration: "firefox"
        });
        wait(30);
        indicator.width = indicator.preferredWidth;
        wait(30);
        check(indicator.preferredWidth <= 480, "long title capped at expanded maxWidth");
        check(indicator.showSecondary, "long title is shown elided");
        check(secondaryLabel.elide === Text.ElideRight, "long title uses right ellipsis");
        check(secondaryLabel.truncated, "long title is gracefully truncated");
        check(primaryLabel.x + primaryLabel.width <= indicator.width, "long primary does not overflow");
        check(secondaryLabel.x + secondaryLabel.width <= indicator.width, "long secondary does not overflow");

        // Narrow constrained width keeps the existing hide-title fallback.
        indicator.width = 120;
        wait(30);
        check(!indicator.showSecondary, "long title hidden when width is too narrow");
        check(!secondaryLabel.visible, "secondary label hidden when width is too narrow");
        check(primaryLabel.x + primaryLabel.width <= indicator.width, "narrow primary stays inside");

        indicator.maxWidth = 260;
    }

    function test_08_active_window_motion_and_reduced_motion() {
        resetMock();
        indicator.maxWidth = 480;
        mockModel.activeTask = makeWindow({
            appName: "Motion App A",
            appId: "motion.a",
            windowTitle: "Motion Title One",
            decoration: "a"
        });
        wait(tokens.motionContent + tokens.motionSpatial + 60);
        indicator.contentReveal = 1;
        wait(10);
        mockModel.activeTask = makeWindow({
            appName: "Motion App B",
            appId: "motion.b",
            windowTitle: "Motion Title Two",
            decoration: "b"
        });
        check(indicator.contentReveal < 1, "identity/title change starts content reveal");
        wait(tokens.motionContent + 60);
        check(Math.abs(indicator.contentReveal - 1) < 0.001, "content reveal settles to opaque");

        var savedReduceMotion = tokens.reduceMotion;
        tokens.reduceMotion = true;
        wait(10);
        indicator.contentReveal = 1;
        mockModel.activeTask = makeWindow({
            appName: "Reduced Motion",
            appId: "reduced.motion",
            windowTitle: "Immediate",
            decoration: "r"
        });
        wait(10);
        check(indicator.contentReveal === 1, "reduced motion skips content fade");
        indicator.width = indicator.preferredWidth;
        wait(10);
        check(Math.abs(indicator.animatedPreferredWidth - indicator.preferredWidth) < 0.5,
            "reduced motion applies width immediately");
        tokens.reduceMotion = savedReduceMotion;
        wait(10);
        indicator.maxWidth = 260;
    }

    function test_99_clean_summary() {
        check(passed > 0 && failed === 0, "active window assertions completed");
        console.log("ACTIVE_WINDOW_TESTS passed=" + passed + " failed=" + failed);
    }
}
