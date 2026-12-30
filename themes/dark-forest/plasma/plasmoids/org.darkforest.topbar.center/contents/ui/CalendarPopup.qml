// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts

import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore

import "CalendarMath.js" as CalendarMath

PlasmaCore.AppletPopup {
    id: popup

    required property QtObject style
    property Item anchorItem: null
    // While true, native hideOnWindowDeactivate is held off until this popup
    // window reports active, so an outgoing popup's focus-loss event cannot
    // dismiss an intentional switch target.
    property bool deactivateGuard: false
    property date today: new Date()
    property int displayedYear: today.getFullYear()
    property int displayedMonth: today.getMonth()

    readonly property var locale: Qt.locale()
    readonly property int firstDayOfWeek: CalendarMath.normalizeWeekday(locale.firstDayOfWeek)
    readonly property int todayYear: today.getFullYear()
    readonly property int todayMonth: today.getMonth()
    readonly property int todayDay: today.getDate()
    readonly property var weekdayOrder: CalendarMath.weekdayOrder(firstDayOfWeek)
    readonly property var monthCells: CalendarMath.buildMonthGrid(displayedYear, displayedMonth, firstDayOfWeek)
    readonly property string monthLabel: CalendarMath.monthYearLabel(locale, displayedYear, displayedMonth, Locale.LongFormat)

    readonly property bool motionEnabled: !(style && style.reduceMotion === true)
    readonly property int motionEaseOut: style && style.motionEaseOut !== undefined ? style.motionEaseOut : Easing.OutCubic
    readonly property real transitionDistance: motionEnabled ? 10 : 0
    readonly property int transitionDuration: style && style.popupStateDuration !== undefined ? style.popupStateDuration : 180
    property real transitionProgress: 1
    property int transitionDirection: 0
    property var previousMonthCells: []
    property string previousMonthLabel: ""

    readonly property real cellWidth: 32
    readonly property real cellHeight: 28
    readonly property real cellSpacing: 4
    readonly property real rowSpacing: 3
    readonly property real padding: style ? style.popupPadding : 14
    readonly property real headerHeight: 26
    readonly property real headerGap: 6
    readonly property real weekdayHeight: 16
    readonly property real weekdayGap: 4
    readonly property real gridWidth: cellWidth * 7 + cellSpacing * 6
    readonly property real gridHeight: cellHeight * 6 + rowSpacing * 5
    readonly property real contentWidth: gridWidth + padding * 2
    readonly property real contentHeight: padding * 2 + headerHeight + headerGap * 2 + 1 + weekdayHeight + weekdayGap + gridHeight

    signal closeRequested()
    signal closed()

    visualParent: anchorItem
    popupDirection: Qt.BottomEdge
    animated: motionEnabled
    hideOnWindowDeactivate: !deactivateGuard

    onVisibleChanged: {
        if (visible) {
            resetToToday();
            requestActivate();
        } else {
            cancelMonthTransition();
            popup.closed();
        }
    }

    function cancelMonthTransition() {
        monthTransition.stop();
        transitionProgress = 1;
        previousMonthCells = [];
        previousMonthLabel = "";
    }

    function resetToToday() {
        cancelMonthTransition();
        displayedYear = todayYear;
        displayedMonth = todayMonth;
    }

    function navigateMonth(delta) {
        if (delta === 0) {
            return;
        }

        // Finish any in-flight transition logically before starting the next
        // one so rapid clicks never overlap or leave stale month cells behind.
        monthTransition.stop();
        transitionProgress = 1;
        previousMonthCells = monthCells;
        previousMonthLabel = monthLabel;

        const target = CalendarMath.addMonths(displayedYear, displayedMonth, delta);
        transitionDirection = delta > 0 ? 1 : -1;
        displayedYear = target.year;
        displayedMonth = target.month;
        transitionProgress = 0;
        monthTransition.restart();
    }

    function showPreviousMonth() {
        navigateMonth(-1);
    }

    function showNextMonth() {
        navigateMonth(1);
    }

    NumberAnimation {
        id: monthTransition

        target: popup
        property: "transitionProgress"
        from: 0
        to: 1
        duration: popup.transitionDuration
        easing.type: popup.motionEaseOut

        onFinished: {
            popup.previousMonthCells = [];
            popup.previousMonthLabel = "";
        }
    }

    component NavButton: QQC2.AbstractButton {
        id: navButton

        required property QtObject style
        property string iconName: ""
        property string tip: ""

        implicitWidth: 24
        implicitHeight: 24
        hoverEnabled: true
        focusPolicy: Qt.StrongFocus
        Accessible.name: navButton.tip

        background: Rectangle {
            radius: navButton.style.buttonRadius
            color: navButton.down
                ? navButton.style.pressedColor
                : ((navButton.hovered || navButton.activeFocus) ? navButton.style.hoverColor : "transparent")
            border.width: navButton.activeFocus ? 1 : 0
            border.color: navButton.style.accent
            Behavior on color {
                ColorAnimation { duration: navButton.style.duration; easing.type: popup.motionEaseOut }
            }
        }

        contentItem: Item {
            Kirigami.Icon {
                anchors.centerIn: parent
                width: 14
                height: 14
                source: navButton.iconName
                color: (navButton.hovered || navButton.activeFocus) ? navButton.style.accent : navButton.style.textSecondary
                opacity: navButton.enabled ? 0.95 : 0.4
            }
        }

        PlasmaCore.ToolTipArea {
            anchors.fill: parent
            active: navButton.tip.length > 0
            interactive: false
            hideOnClick: true
            mainText: navButton.tip
            textFormat: Text.PlainText
        }
    }

    Component {
        id: dayCellComponent

        Item {
            id: dayCell

            required property var modelData

            readonly property bool isToday: modelData.year === popup.todayYear
                && modelData.month === popup.todayMonth
                && modelData.day === popup.todayDay
            readonly property bool isTodayInMonth: isToday && modelData.inMonth
            readonly property color dayColor: {
                if (isTodayInMonth) {
                    return Kirigami.Theme.highlightedTextColor;
                }
                if (isToday) {
                    return popup.style.accent;
                }
                return modelData.inMonth ? popup.style.textPrimary : popup.style.textMuted;
            }

            width: popup.cellWidth
            height: popup.cellHeight
            Accessible.role: Accessible.StaticText
            Accessible.name: modelData.date.toLocaleDateString(popup.locale, Locale.LongFormat)

            HoverHandler {
                id: dayHover

                enabled: dayCell.modelData.inMonth && !dayCell.isToday
            }

            Rectangle {
                anchors.centerIn: parent
                width: 28
                height: 28
                radius: popup.style.buttonRadius
                color: {
                    if (dayCell.isTodayInMonth) {
                        return popup.style.accent;
                    }
                    if (dayCell.isToday) {
                        return "transparent";
                    }
                    if (dayHover.hovered) {
                        return popup.style.hoverColor;
                    }
                    return "transparent";
                }
                border.width: dayCell.isToday && !dayCell.isTodayInMonth ? 1 : 0
                border.color: popup.style.accent
                Behavior on color {
                    ColorAnimation { duration: popup.style.duration; easing.type: popup.motionEaseOut }
                }
            }

            Text {
                anchors.centerIn: parent
                text: dayCell.modelData.day
                textFormat: Text.PlainText
                font.family: popup.style.fontFamily
                font.pixelSize: popup.style.bodyPixelSize
                font.weight: dayCell.isToday ? Font.DemiBold : Font.Normal
                color: dayCell.dayColor
            }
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

        Keys.onEscapePressed: popup.closeRequested()

        ColumnLayout {
            id: content

            anchors.fill: parent
            anchors.margins: popup.padding
            spacing: 0

            RowLayout {
                Layout.fillWidth: true
                Layout.preferredHeight: popup.headerHeight
                Layout.maximumHeight: popup.headerHeight
                spacing: 4

                Item {
                    id: monthLabelHost

                    Layout.fillWidth: true
                    Layout.preferredHeight: popup.headerHeight
                    Layout.alignment: Qt.AlignVCenter
                    clip: true

                    Text {
                        x: -popup.transitionDirection * popup.transitionDistance * popup.transitionProgress
                        y: 0
                        width: monthLabelHost.width
                        height: monthLabelHost.height
                        verticalAlignment: Text.AlignVCenter
                        opacity: 1 - popup.transitionProgress
                        visible: opacity > 0
                        font.family: popup.style.fontFamily
                        font.pixelSize: popup.style.clockPixelSize + 1
                        font.weight: Font.DemiBold
                        color: popup.style.textPrimary
                        text: popup.previousMonthLabel
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                        maximumLineCount: 1
                        wrapMode: Text.NoWrap
                    }

                    Text {
                        x: popup.transitionDirection * popup.transitionDistance * (1 - popup.transitionProgress)
                        y: 0
                        width: monthLabelHost.width
                        height: monthLabelHost.height
                        verticalAlignment: Text.AlignVCenter
                        opacity: popup.transitionProgress
                        visible: opacity > 0
                        font.family: popup.style.fontFamily
                        font.pixelSize: popup.style.clockPixelSize + 1
                        font.weight: Font.DemiBold
                        color: popup.style.textPrimary
                        text: popup.monthLabel
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                        maximumLineCount: 1
                        wrapMode: Text.NoWrap
                    }
                }

                NavButton {
                    style: popup.style
                    iconName: "go-previous-symbolic"
                    tip: i18nc("@action:button", "Previous month")
                    onClicked: popup.showPreviousMonth()
                }

                NavButton {
                    style: popup.style
                    iconName: "go-next-symbolic"
                    tip: i18nc("@action:button", "Next month")
                    onClicked: popup.showNextMonth()
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 1
                Layout.topMargin: popup.headerGap
                Layout.bottomMargin: popup.headerGap
                color: popup.style.moduleBorderColor
            }

            Row {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: popup.gridWidth
                Layout.preferredHeight: popup.weekdayHeight
                spacing: popup.cellSpacing

                Repeater {
                    model: popup.weekdayOrder

                    Text {
                        id: weekdayLabel

                        required property int modelData

                        width: popup.cellWidth
                        height: popup.weekdayHeight
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        font.family: popup.style.fontFamily
                        font.pixelSize: popup.style.smallPixelSize
                        font.weight: Font.Medium
                        color: popup.style.textSecondary
                        text: popup.locale.dayName(weekdayLabel.modelData, Locale.ShortFormat)
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                        maximumLineCount: 1
                        wrapMode: Text.NoWrap
                        fontSizeMode: Text.HorizontalFit
                        minimumPixelSize: 8
                    }
                }
            }

            Item {
                id: dayGridViewport

                Layout.alignment: Qt.AlignHCenter
                Layout.topMargin: popup.weekdayGap
                Layout.preferredWidth: popup.gridWidth
                Layout.preferredHeight: popup.gridHeight
                implicitWidth: popup.gridWidth
                implicitHeight: popup.gridHeight

                Grid {
                    id: outgoingDayGrid

                    objectName: "calendarOutgoingGrid"
                    x: -popup.transitionDirection * popup.transitionDistance * popup.transitionProgress
                    y: 0
                    opacity: 1 - popup.transitionProgress
                    visible: opacity > 0
                    columns: 7
                    columnSpacing: popup.cellSpacing
                    rowSpacing: popup.rowSpacing

                    Repeater {
                        model: popup.previousMonthCells
                        delegate: dayCellComponent
                    }
                }

                Grid {
                    id: incomingDayGrid

                    objectName: "calendarIncomingGrid"
                    x: popup.transitionDirection * popup.transitionDistance * (1 - popup.transitionProgress)
                    y: 0
                    opacity: popup.transitionProgress
                    visible: opacity > 0
                    columns: 7
                    columnSpacing: popup.cellSpacing
                    rowSpacing: popup.rowSpacing

                    Repeater {
                        model: popup.monthCells
                        delegate: dayCellComponent
                    }
                }
            }
        }
    }
}
