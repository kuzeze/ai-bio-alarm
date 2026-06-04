#!/usr/bin/env python3
"""ai-bio-alarm — your heart rate as a stress alarm that takes over the screen.

Reads heart rate from any standard BLE strap, computes a personalized stress
index, and when stress crosses a threshold, slams a full-screen reminder onto
your Mac. It's a nudge, not a lock (Esc closes it).

Usage:
  python monitor.py                          # stress trigger at 70/100
  python monitor.py --name WHOOP             # if your strap isn't auto-found
  python monitor.py --threshold 60           # easier to trigger
  python monitor.py --hr 110                 # simple mode: trigger on raw heart rate (most reliable)
  python monitor.py --command "STOP" --reason "Step away for 5 minutes"
"""
import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path

from bleak import BleakClient

import ble_hr
from stress import StressEstimator

HERE = Path(__file__).resolve().parent
STATE = Path("/tmp/ai_bio_alarm.json")     # shared with the on-screen display


def opt(name, default):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default


async def main():
    threshold = float(opt("--threshold", "70"))
    hr_override = opt("--hr", None)              # simple mode: trigger on raw heart rate
    name_hint = opt("--name", None)
    command = opt("--command", "压力太大了")     # big text on the red screen
    reason = opt("--reason", "休息一下")         # subtitle on the red screen

    print("Scanning for a BLE heart-rate strap…")
    print("(turn off your phone's Bluetooth so it doesn't hold the strap)")
    dev = await ble_hr.find_strap(name_hint)
    if not dev:
        print("No strap found. WHOOP users: try  python monitor.py --name WHOOP")
        return

    est = StressEstimator()
    state = {"last": None, "latched": False}

    def on_hr(_char, data):
        parsed = ble_hr.parse_hr_measurement(bytes(data))
        if parsed:
            state["last"] = est.update(parsed[0], parsed[1])

    async with BleakClient(dev.address) as client:
        await client.start_notify(ble_hr.HR_MEASUREMENT, on_hr)
        subprocess.Popen([sys.executable, str(HERE / "hr_display.py")])   # big live display
        print(f"Connected to {dev.name}. Trigger at stress ≥ {threshold:.0f}/100. Ctrl-C to quit.\n")
        while True:
            await asyncio.sleep(1)
            s = state["last"]
            if not s:
                continue
            STATE.write_text(json.dumps({**s, "threshold": threshold, "t": time.time()}))
            over = (s["hr"] >= float(hr_override)) if hr_override else (s["stress"] >= threshold)
            if over and not state["latched"]:
                state["latched"] = True
                print(f"stress {s['stress']:>3}/100  hr {s['hr']}  🔴 TRIGGER → screen goes red")
                subprocess.Popen([sys.executable, str(HERE / "overlay.py"),
                                  "--command", command, "--reason", reason])
            elif not over:
                state["latched"] = False    # dropped below → re-armed
                print(f"stress {s['stress']:>3}/100   hr {s['hr']}   hrv {s['hrv']}")
            else:
                print(f"stress {s['stress']:>3}/100   ⚠ still over threshold")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nbye")
