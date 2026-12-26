// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

import QtQuick

/*
 * Authoritative lifecycle model for the two native PlasmaCore.AppletPopup
 * windows owned by the center applet.
 *
 * Native AppletPopup windows hide themselves when their window deactivates
 * (hideOnWindowDeactivate).  Switching directly from one popup to the other
 * used to publish the new popup before the outgoing window had finished
 * hiding; the outgoing window's focus-loss event could then deactivate and
 * dismiss the newly opened popup, leaving both closed.
 *
 * State model:
 *  - activeKind: the one popup that is allowed to be visible.
 *  - pendingKind: an intentional target waiting for the outgoing popup's
 *    closed() event; it is promoted in that event, never by a timer.
 *  - guardKind: a newly activated popup whose native auto-dismiss is held off
 *    until its window reports active; this prevents a stale deactivation
 *    event from the outgoing popup from dismissing it.
 *  - pressKind/pressWasOpen: pointer intent recorded at press so a click on
 *    the already-open anchor closes it even if native dismissal happened in
 *    between press and release.
 */
QtObject {
    id: state

    readonly property int noneKind: 0
    readonly property int calendarKind: 1
    readonly property int weatherKind: 2

    property int activeKind: noneKind
    property int pendingKind: noneKind
    property int guardKind: noneKind
    property int pressKind: noneKind
    property bool pressWasOpen: false

    readonly property bool calendarOpen: activeKind === calendarKind
    readonly property bool weatherOpen: activeKind === weatherKind
    readonly property bool calendarGuarded: guardKind === calendarKind
    readonly property bool weatherGuarded: guardKind === weatherKind

    function isKnownKind(kind) {
        return kind === calendarKind || kind === weatherKind;
    }

    function canOpen(kind, weatherEnabled) {
        return kind === calendarKind || (kind === weatherKind && Boolean(weatherEnabled));
    }

    function guardActive(kind) {
        return guardKind === kind;
    }

    function activate(kind) {
        // Arm the activation guard before making the native window visible so
        // its hideOnWindowDeactivate binding sees the guard immediately.
        guardKind = kind;
        activeKind = kind;
    }

    function close(kind) {
        if (kind === undefined) {
            activeKind = noneKind;
            pendingKind = noneKind;
            guardKind = noneKind;
            return;
        }
        if (activeKind === kind) {
            activeKind = noneKind;
        }
        if (pendingKind === kind) {
            pendingKind = noneKind;
        }
        if (guardKind === kind) {
            guardKind = noneKind;
        }
    }

    function requestOpen(kind, weatherEnabled) {
        if (!isKnownKind(kind)) {
            return;
        }
        if (!canOpen(kind, weatherEnabled)) {
            if (activeKind === kind) {
                activeKind = noneKind;
            }
            if (pendingKind === kind) {
                pendingKind = noneKind;
            }
            if (guardKind === kind) {
                guardKind = noneKind;
            }
            return;
        }
        if (activeKind === kind) {
            return;
        }
        if (activeKind !== noneKind) {
            // Close the outgoing popup first.  popupClosed() promotes the
            // pending target after the native close notification.
            pendingKind = kind;
            guardKind = noneKind;
            activeKind = noneKind;
            return;
        }
        pendingKind = noneKind;
        activate(kind);
    }

    function open(kind, weatherEnabled) {
        requestOpen(kind, weatherEnabled);
    }

    function toggle(kind, weatherEnabled) {
        if (!isKnownKind(kind)) {
            return;
        }
        if (kind === weatherKind && !weatherEnabled) {
            if (activeKind === weatherKind || pendingKind === weatherKind) {
                close(weatherKind);
            }
            return;
        }
        if (activeKind === kind) {
            // Repeated activation of the active indicator closes normally.
            close(kind);
            return;
        }
        if (pendingKind === kind) {
            // Double activation while the outgoing popup is still closing
            // cancels the pending switch rather than opening another popup.
            pendingKind = noneKind;
            return;
        }
        if (pendingKind !== noneKind) {
            pendingKind = kind;
            if (weatherKind === kind && !weatherEnabled) {
                pendingKind = noneKind;
            }
            return;
        }
        requestOpen(kind, weatherEnabled);
    }

    function anchorPressed(kind) {
        pressKind = kind;
        pressWasOpen = activeKind === kind;
    }

    function anchorCanceled(kind) {
        if (pressKind === kind) {
            pressKind = noneKind;
            pressWasOpen = false;
        }
    }

    function anchorClicked(kind, weatherEnabled) {
        const wasOpen = pressKind === kind && pressWasOpen;
        pressKind = noneKind;
        pressWasOpen = false;

        if (wasOpen) {
            close(kind);
            return;
        }
        toggle(kind, weatherEnabled);
    }

    // Native popup closed notification (visible became false).  This is also
    // the single hand-off point for intentional switches: once the outgoing
    // popup reports closed, the pending target opens guarded until active.
    function popupClosed(kind, weatherEnabled) {
        if (activeKind === kind) {
            activeKind = noneKind;
        }
        if (guardKind === kind) {
            guardKind = noneKind;
        }
        if (pendingKind !== noneKind) {
            const target = pendingKind;
            pendingKind = noneKind;
            if (canOpen(target, weatherEnabled)) {
                activate(target);
            } else {
                activeKind = noneKind;
                guardKind = noneKind;
            }
        }
    }

    // Compatibility alias for callers that only report a popup hide; it uses
    // the same close/hand-off path as popupClosed().
    function popupHidden(kind, weatherEnabled) {
        popupClosed(kind, weatherEnabled === undefined ? true : weatherEnabled);
    }

    // Called when the native popup window reports active=true.  Only then is
    // native hideOnWindowDeactivate allowed to arm for this popup.
    function popupActivated(kind) {
        if (guardKind === kind) {
            guardKind = noneKind;
        }
    }

    function reset() {
        activeKind = noneKind;
        pendingKind = noneKind;
        guardKind = noneKind;
        pressKind = noneKind;
        pressWasOpen = false;
    }
}
