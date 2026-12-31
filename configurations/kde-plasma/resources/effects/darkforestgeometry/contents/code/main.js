// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

"use strict";

const DEFAULT_DURATION = 220;

function copyRect(g) {
    return { x: g.x, y: g.y, width: g.width, height: g.height };
}

function rectsClose(a, b) {
    return Math.abs(a.x - b.x) < 0.5 &&
        Math.abs(a.y - b.y) < 0.5 &&
        Math.abs(a.width - b.width) < 0.5 &&
        Math.abs(a.height - b.height) < 0.5;
}

function lerp(a, b, t) {
    return a + (b - a) * t;
}

function lerpRect(a, b, t) {
    return {
        x: lerp(a.x, b.x, t),
        y: lerp(a.y, b.y, t),
        width: lerp(a.width, b.width, t),
        height: lerp(a.height, b.height, t)
    };
}

function easeOutCubic(t) {
    const p = Math.max(0, Math.min(1, t));
    const inv = 1 - p;
    return 1 - inv * inv * inv;
}

function easeInCubic(t) {
    const p = Math.max(0, Math.min(1, t));
    return p * p * p;
}

// Interpolates non-maximized geometry changes (notably quick-tile/snap) and
// supplies a restrained minimize/restore path to the Dock icon. Native
// maximize/fullscreen/open-close/slide effects remain enabled separately.
class DarkForestGeometryEffect {
    constructor() {
        this.duration = DEFAULT_DURATION;
        this.loadConfig();
        effect.configChanged.connect(this.loadConfig.bind(this));
        effect.animationEnded.connect(this.onAnimationEnded.bind(this));
        effects.windowAdded.connect(this.manage.bind(this));
        for (const w of effects.stackingOrder) {
            this.manage(w);
        }
    }

    loadConfig() {
        const value = effect.readConfig("Duration", DEFAULT_DURATION);
        const duration = (typeof value === "number" && value > 0) ? value : DEFAULT_DURATION;
        this.duration = Math.max(1, animationTime(duration));
    }

    isEligible(w) {
        if (!w || w.deleted || !w.managed || !w.visible || w.minimized) {
            return false;
        }
        if (w.dock || w.desktopWindow || w.splash || w.popupWindow ||
            w.outline || w.lockScreen || w.appletPopup) {
            return false;
        }
        return w.normalWindow || w.dialog;
    }

    manage(w) {
        if (w.__dfGeometryManaged) {
            return;
        }
        w.__dfGeometryManaged = true;
        w.__dfSkipGeometry = false;
        w.__dfUserMoving = false;
        w.__dfGeometryAnim = null;
        w.__dfMinimizeAnim = null;
        w.windowFrameGeometryChanged.connect(this.onGeometryChanged.bind(this));
        w.windowMaximizedStateAboutToChange.connect(this.onMaxAbout.bind(this));
        w.windowMaximizedStateChanged.connect(this.onMaxChanged.bind(this));
        w.windowFullScreenChanged.connect(this.onFullScreenChanged.bind(this));
        w.windowStartUserMovedResized.connect(this.onUserStart.bind(this));
        w.windowFinishUserMovedResized.connect(this.onUserFinish.bind(this));
        w.minimizedChanged.connect(this.onMinimizedChanged.bind(this));
    }

    currentGeometryAnimRect(w) {
        const anim = w.__dfGeometryAnim;
        if (!anim) {
            return null;
        }
        const elapsed = Date.now() - anim.startTime;
        if (elapsed >= anim.duration) {
            return null;
        }
        const p = easeOutCubic(elapsed / anim.duration);
        return lerpRect(anim.fromRect, anim.toRect, p);
    }

    cancelGeometryAnim(w, clearBlur) {
        const anim = w.__dfGeometryAnim;
        if (!anim) {
            return;
        }
        cancel(anim.ids);
        w.__dfGeometryAnim = null;
        if (clearBlur) {
            w.setData(Effect.WindowForceBlurRole, null);
        }
    }

    cancelMinimizeAnim(w, clearBlur) {
        const anim = w.__dfMinimizeAnim;
        if (!anim) {
            return;
        }
        cancel(anim.ids);
        w.__dfMinimizeAnim = null;
        if (clearBlur) {
            w.setData(Effect.WindowForceBlurRole, null);
        }
    }

    onMaxAbout(w) {
        if (!w) {
            return;
        }
        w.__dfSkipGeometry = true;
        this.cancelGeometryAnim(w, true);
    }

    onMaxChanged(w) {
        if (!w) {
            return;
        }
        w.__dfSkipGeometry = false;
    }

    onFullScreenChanged(w) {
        if (!w) {
            return;
        }
        // Native fullscreen effect handles this transition; drop any tile animation.
        this.cancelGeometryAnim(w, true);
    }

    onUserStart(w) {
        if (!w) {
            return;
        }
        w.__dfUserMoving = true;
        this.cancelGeometryAnim(w, true);
    }

    onUserFinish(w) {
        if (!w) {
            return;
        }
        w.__dfUserMoving = false;
    }

    isFullscreenGeometry(w, g) {
        if (w.fullScreen) {
            return true;
        }
        if (!w.screen || !w.screen.geometry) {
            return g.width >= displayWidth() && g.height >= displayHeight();
        }
        const sg = w.screen.geometry;
        return Math.abs(g.x - sg.x) < 1 && Math.abs(g.y - sg.y) < 1 &&
            Math.abs(g.width - sg.width) < 1 && Math.abs(g.height - sg.height) < 1;
    }

    onGeometryChanged(w, oldGeometry) {
        if (!w) {
            return;
        }
        // Interactive move/resize tracks the pointer directly; never add latency.
        if (w.__dfUserMoving) {
            return;
        }
        const skip = w.__dfSkipGeometry;
        w.__dfSkipGeometry = false;
        let fromRect = this.currentGeometryAnimRect(w);
        if (w.__dfGeometryAnim) {
            this.cancelGeometryAnim(w, true);
        }
        if (skip) {
            return;
        }
        if (!this.isEligible(w)) {
            return;
        }
        const toRect = copyRect(w.geometry);
        if (this.isFullscreenGeometry(w, toRect)) {
            return;
        }
        if (!oldGeometry || oldGeometry.width <= 1 || oldGeometry.height <= 1) {
            return;
        }
        if (!fromRect) {
            fromRect = copyRect(oldGeometry);
        }
        if (rectsClose(fromRect, toRect)) {
            return;
        }
        this.animateGeometry(w, fromRect, toRect);
    }

    animateGeometry(w, fromRect, toRect) {
        if (this.duration <= 0) {
            return;
        }
        this.cancelMinimizeAnim(w, false);
        w.setData(Effect.WindowForceBlurRole, true);
        const offsetX = fromRect.x - toRect.x - (toRect.width - fromRect.width) / 2;
        const offsetY = fromRect.y - toRect.y - (toRect.height - fromRect.height) / 2;
        const ids = animate({
            window: w,
            duration: this.duration,
            curve: QEasingCurve.OutCubic,
            animations: [
                {
                    type: Effect.Size,
                    from: { value1: fromRect.width, value2: fromRect.height },
                    to: { value1: toRect.width, value2: toRect.height },
                    curve: QEasingCurve.OutCubic
                },
                {
                    type: Effect.Translation,
                    from: { value1: offsetX, value2: offsetY },
                    to: { value1: 0, value2: 0 },
                    curve: QEasingCurve.OutCubic
                }
            ]
        });
        w.__dfGeometryAnim = {
            ids: ids,
            fromRect: fromRect,
            toRect: toRect,
            startTime: Date.now(),
            duration: this.duration
        };
    }

    minimizeTarget(w) {
        const geom = w.geometry;
        const icon = w.iconGeometry;
        if (icon && icon.width > 0 && icon.height > 0) {
            return copyRect(icon);
        }
        if (icon && icon.height > 0) {
            const size = Math.max(16, Math.min(icon.height, Math.min(geom.width, geom.height)));
            const cx = icon.x + icon.width / 2;
            const cy = icon.y + icon.height / 2;
            return { x: cx - size / 2, y: cy - size / 2, width: size, height: size };
        }
        const size = Math.max(16, Math.min(36, Math.min(geom.width, geom.height)));
        return {
            x: geom.x + geom.width / 2 - size / 2,
            y: geom.y + geom.height / 2 - size / 2,
            width: size,
            height: size
        };
    }

    currentMinimizeState(w) {
        const anim = w.__dfMinimizeAnim;
        if (!anim) {
            return null;
        }
        const elapsed = Date.now() - anim.startTime;
        if (elapsed >= anim.duration) {
            return null;
        }
        const p = anim.minimizing ? easeInCubic(elapsed / anim.duration) : easeOutCubic(elapsed / anim.duration);
        return {
            rect: lerpRect(anim.fromRect, anim.toRect, p),
            opacity: lerp(anim.fromOpacity, anim.toOpacity, p)
        };
    }

    onMinimizedChanged(w) {
        if (!w || !w.managed || w.deleted || w.dock || w.desktopWindow ||
            w.splash || w.popupWindow || w.outline || w.lockScreen || w.appletPopup) {
            return;
        }
        if (!(w.normalWindow || w.dialog)) {
            return;
        }
        const existing = this.currentMinimizeState(w);
        if (w.__dfMinimizeAnim) {
            this.cancelMinimizeAnim(w, true);
        }
        this.cancelGeometryAnim(w, true);
        if (effects.hasActiveFullScreenEffect) {
            return;
        }
        const fullRect = copyRect(w.geometry);
        const iconRect = this.minimizeTarget(w);
        if (w.minimized) {
            const fromRect = existing ? existing.rect : fullRect;
            const fromOpacity = existing ? existing.opacity : 1;
            this.animateMinimize(w, fromRect, iconRect, fromOpacity, 0, true);
        } else {
            const fromRect = existing ? existing.rect : iconRect;
            const fromOpacity = existing ? existing.opacity : 0;
            this.animateMinimize(w, fromRect, fullRect, fromOpacity, 1, false);
        }
    }

    animateMinimize(w, fromRect, toRect, fromOpacity, toOpacity, minimizing) {
        if (this.duration <= 0) {
            return;
        }
        const curve = minimizing ? QEasingCurve.InCubic : QEasingCurve.OutCubic;
        const geom = w.geometry;
        const actualCx = geom.x + geom.width / 2;
        const actualCy = geom.y + geom.height / 2;
        const fromCx = fromRect.x + fromRect.width / 2;
        const fromCy = fromRect.y + fromRect.height / 2;
        const toCx = toRect.x + toRect.width / 2;
        const toCy = toRect.y + toRect.height / 2;
        const ids = animate({
            window: w,
            duration: this.duration,
            curve: curve,
            keepAlive: false,
            animations: [
                {
                    type: Effect.Size,
                    from: { value1: fromRect.width, value2: fromRect.height },
                    to: { value1: toRect.width, value2: toRect.height },
                    curve: curve
                },
                {
                    type: Effect.Translation,
                    from: { value1: fromCx - actualCx, value2: fromCy - actualCy },
                    to: { value1: toCx - actualCx, value2: toCy - actualCy },
                    curve: curve
                },
                {
                    type: Effect.Opacity,
                    from: fromOpacity,
                    to: toOpacity,
                    curve: curve
                }
            ]
        });
        w.__dfMinimizeAnim = {
            ids: ids,
            fromRect: fromRect,
            toRect: toRect,
            fromOpacity: fromOpacity,
            toOpacity: toOpacity,
            minimizing: minimizing,
            startTime: Date.now(),
            duration: this.duration
        };
    }

    onAnimationEnded(w, animationId) {
        if (!w) {
            return;
        }
        for (const key of ["__dfGeometryAnim", "__dfMinimizeAnim"]) {
            const anim = w[key];
            if (!anim) {
                continue;
            }
            const remaining = [];
            let matched = false;
            for (let i = 0; i < anim.ids.length; ++i) {
                const id = anim.ids[i];
                if (!matched && id == animationId) {
                    matched = true;
                } else {
                    remaining.push(id);
                }
            }
            if (!matched) {
                continue;
            }
            if (remaining.length === 0) {
                w[key] = null;
                w.setData(Effect.WindowForceBlurRole, null);
            } else {
                anim.ids = remaining;
            }
        }
    }
}

new DarkForestGeometryEffect();
