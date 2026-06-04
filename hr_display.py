#!/usr/bin/env python3
"""Full-screen live stress display (macOS, native AppKit).

Reads /tmp/ai_bio_alarm.json (written by monitor.py) and shows a giant stress
number + a bar climbing toward the trigger line, colored green -> amber -> red.
Launched automatically by monitor.py; the red overlay covers it when it fires.

Usage:
  python hr_display.py            # full-screen
  python hr_display.py --smoke    # build but don't show (self-test)
"""
import json
import sys
import time
from pathlib import Path

from AppKit import (
    NSApplication, NSApp, NSWindow, NSColor, NSFont, NSScreen, NSTextField, NSView, NSEvent,
)
from Foundation import NSMakeRect, NSTimer

STATE = Path("/tmp/ai_bio_alarm.json")

STYLE_BORDERLESS = 0
BACKING_BUFFERED = 2
LEVEL = 1000                       # screensaver level: covers desktop/terminal; red overlay still covers this
MASK_KEYDOWN = 1 << 10
POLICY_REGULAR = 0
ALIGN_CENTER = 1


def C(r, g, b):
    return NSColor.colorWithSRGBRed_green_blue_alpha_(r, g, b, 1.0)


DARK = C(0.05, 0.06, 0.08)
TRACK = C(0.16, 0.18, 0.22)
GRAY = C(0.60, 0.64, 0.70)
GREEN = C(0.24, 0.86, 0.52)
AMBER = C(1.00, 0.70, 0.12)
RED = C(1.00, 0.23, 0.19)


def color_for(ratio):
    if ratio >= 1.0:
        return RED
    if ratio >= 0.85:
        return AMBER
    return GREEN


def label(frame, size, color, bold=True, mono=False):
    f = NSTextField.labelWithString_("")
    f.setFrame_(frame)
    f.setAlignment_(ALIGN_CENTER)
    f.setTextColor_(color)
    if mono:
        f.setFont_(NSFont.monospacedDigitSystemFontOfSize_weight_(size, 0.5))
    else:
        f.setFont_(NSFont.boldSystemFontOfSize_(size) if bold else NSFont.systemFontOfSize_(size))
    f.setBackgroundColor_(NSColor.clearColor())
    f.setBezeled_(False)
    f.setDrawsBackground_(False)
    f.setEditable_(False)
    f.setSelectable_(False)
    return f


def bar(frame, color, radius):
    v = NSView.alloc().initWithFrame_(frame)
    v.setWantsLayer_(True)
    v.layer().setBackgroundColor_(color.CGColor())
    v.layer().setCornerRadius_(radius)
    return v


def main():
    smoke = "--smoke" in sys.argv[1:]

    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(POLICY_REGULAR)

    screen = NSScreen.mainScreen()
    rect = screen.frame()
    w, h = rect.size.width, rect.size.height

    win = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        rect, STYLE_BORDERLESS, BACKING_BUFFERED, False)
    win.setLevel_(LEVEL)
    win.setOpaque_(True)
    win.setBackgroundColor_(DARK)
    cv = win.contentView()

    title = label(NSMakeRect(0, h * 0.66, w, 60), 30, GRAY, bold=True)
    big = label(NSMakeRect(0, h * 0.30, w, h * 0.36), h * 0.30, GREEN, mono=True)
    unit = label(NSMakeRect(0, h * 0.24, w, 50), 30, GRAY, bold=True)
    unit.setStringValue_("STRESS / 100")
    track_w = w * 0.5
    track_x = w * 0.25
    track = bar(NSMakeRect(track_x, h * 0.17, track_w, 16), TRACK, 8)
    fill = bar(NSMakeRect(track_x, h * 0.17, 1, 16), GREEN, 8)
    for v in (title, big, unit, track, fill):
        cv.addSubview_(v)

    if smoke:
        print("OK: stress display built (full-screen, not shown)")
        return

    def tick(_timer):
        stress, threshold, fresh = None, 70.0, False
        try:
            if STATE.exists() and time.time() - STATE.stat().st_mtime < 5:
                d = json.loads(STATE.read_text())
                stress = d.get("stress")
                threshold = float(d.get("threshold", 70))
                fresh = stress is not None
        except Exception:
            pass
        title.setStringValue_("LIVE STRESS     ·     from your heart rate")
        if not fresh:
            big.setStringValue_("—")
            big.setTextColor_(GRAY)
            fill.setFrame_(NSMakeRect(track_x, h * 0.17, 1, 16))
            return
        ratio = stress / threshold if threshold else 0.0    # 100% = trigger line
        col = color_for(ratio)
        big.setStringValue_(str(int(round(stress))))
        big.setTextColor_(col)
        fw = max(1.0, min(1.0, ratio) * track_w)
        fill.setFrame_(NSMakeRect(track_x, h * 0.17, fw, 16))
        fill.layer().setBackgroundColor_(col.CGColor())

    def on_key(event):
        if event.keyCode() == 53:        # Esc
            NSApp().terminate_(None)
        return None
    NSEvent.addLocalMonitorForEventsMatchingMask_handler_(MASK_KEYDOWN, on_key)

    win.makeKeyAndOrderFront_(None)
    app.activateIgnoringOtherApps_(True)
    NSTimer.scheduledTimerWithTimeInterval_repeats_block_(0.25, True, tick)
    print("stress display up. close: Esc, or  pkill -f hr_display.py", flush=True)
    app.run()


if __name__ == "__main__":
    main()
