#!/usr/bin/env python3
"""Full-screen red reminder overlay (macOS, native AppKit).

Covers every display — including other apps' native full-screen Spaces — with a
red screen and a big message. A nudge, not a prison: Esc closes it, and so do
Cmd-Tab / force-quit (macOS never lets an app truly lock out the machine owner).

Usage:
  python overlay.py --command "STOP" --reason "Step away for 5 minutes"
  python overlay.py --seconds 30        # auto-dismiss after 30s
  python overlay.py --smoke             # build windows but don't show (self-test)
"""
import sys

from AppKit import (
    NSApplication, NSApp, NSWindow, NSColor, NSFont, NSScreen, NSTextField, NSEvent,
)
from Foundation import NSMakeRect, NSTimer

STYLE_BORDERLESS = 0
BACKING_BUFFERED = 2
LEVEL_OVERLAY = 2147483631          # ~CGShieldingWindowLevel: above menu bar / Dock / screensaver
MASK_KEYDOWN = 1 << 10
POLICY_ACCESSORY = 1               # don't steal foreground -> won't kick you out of a full-screen Space
ALIGN_CENTER = 1
COLLECT = (1 << 0) | (1 << 4) | (1 << 8)   # CanJoinAllSpaces | Stationary | FullScreenAuxiliary
RED = NSColor.colorWithCalibratedRed_green_blue_alpha_(0.80, 0.02, 0.10, 1.0)


def opt(args, name, default):
    return args[args.index(name) + 1] if name in args else default


def label(text, frame, size, color, bold=False):
    f = NSTextField.labelWithString_(text)
    f.setFrame_(frame)
    f.setAlignment_(ALIGN_CENTER)
    f.setTextColor_(color)
    f.setFont_(NSFont.boldSystemFontOfSize_(size) if bold else NSFont.systemFontOfSize_(size))
    f.setBackgroundColor_(NSColor.clearColor())
    f.setBezeled_(False)
    f.setDrawsBackground_(False)
    f.setEditable_(False)
    f.setSelectable_(False)
    return f


def make_window(rect, command, reason):
    w, h = rect.size.width, rect.size.height
    win = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        rect, STYLE_BORDERLESS, BACKING_BUFFERED, False)
    win.setLevel_(LEVEL_OVERLAY)
    win.setOpaque_(True)
    win.setBackgroundColor_(RED)
    win.setCollectionBehavior_(COLLECT)
    cv = win.contentView()
    white = NSColor.whiteColor()
    pink = NSColor.colorWithCalibratedRed_green_blue_alpha_(1, 0.85, 0.85, 1)
    cmd_label = label(command, NSMakeRect(0, h * 0.44, w, h * 0.20),
                      min(180.0, h * 0.16), white, bold=True)
    cv.addSubview_(cmd_label)
    reason_label = None
    if reason:
        reason_label = label(reason, NSMakeRect(w * 0.1, h * 0.30, w * 0.8, h * 0.12), 30, pink)
        cv.addSubview_(reason_label)
    return win, cmd_label, reason_label


def main():
    args = sys.argv[1:]
    command = opt(args, "--command", "STOP")
    reason = opt(args, "--reason", "")
    seconds = float(opt(args, "--seconds", "0"))
    smoke = "--smoke" in args

    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(POLICY_ACCESSORY)

    screens = list(NSScreen.screens() or [NSScreen.mainScreen()])
    items = [make_window(s.frame(), command, reason) for s in screens]
    windows = [it[0] for it in items]

    if smoke:
        print(f"OK: overlay built across {len(windows)} screen(s), command={command!r}")
        return

    def on_key(event):
        if event.keyCode() == 53:        # Esc
            NSApp().terminate_(None)
        return None                      # swallow other keys while up
    NSEvent.addLocalMonitorForEventsMatchingMask_handler_(MASK_KEYDOWN, on_key)

    for win in windows:
        win.makeKeyAndOrderFront_(None)
        win.orderFrontRegardless()       # paint onto the current Space (incl. other apps' full-screen)

    # type the command + reason out character by character
    for _w, cmd_label, reason_label in items:
        cmd_label.setStringValue_("")
        if reason_label:
            reason_label.setStringValue_("")
    total_cmd = max(1, len(command))
    total_reason = len(reason)
    st = {"i": 0}

    def type_tick(timer):
        st["i"] += 1
        i = st["i"]
        cmd_text = command[: min(total_cmd, i)]
        reason_text = reason[: min(total_reason, max(0, i - total_cmd - 2))]
        for _w, cmd_label, reason_label in items:
            cmd_label.setStringValue_(cmd_text)
            if reason_label:
                reason_label.setStringValue_(reason_text)
        if i >= total_cmd + total_reason + 2:
            timer.invalidate()

    NSTimer.scheduledTimerWithTimeInterval_repeats_block_(0.075, True, type_tick)
    if seconds > 0:
        NSTimer.scheduledTimerWithTimeInterval_repeats_block_(
            seconds, False, lambda _t: NSApp().terminate_(None))
    print("overlay up. close: Esc, or  pkill -f overlay.py", flush=True)
    app.run()


if __name__ == "__main__":
    main()
