# ai-bio-alarm

**Your heart rate, as a stress alarm that takes over your screen.**

When your stress spikes, your whole screen turns red and tells you to stop.

It reads your heart rate live over **standard Bluetooth** from any heart-rate
strap (WHOOP 5.0, Polar, Garmin, …), computes a personalized stress index, and
when stress crosses a threshold it slams a full-screen reminder onto your Mac.

It's a **nudge, not a prison** — `Esc` closes it. (More on that below.)

> Why this exists: wearables measure you tens of thousands of times a day, but
> the data mostly rots in an app. I wanted the signal to *act* — to interrupt me
> *before* I burn out, not after I go ask why I feel bad.

---

## How it works

```
BLE heart-rate strap  ──►  monitor.py  ──►  stress index  ──►  red full-screen reminder
   (standard 0x2A37)        (live HR+RR)     (HRV + HR)          (overlay.py)
```

- **Reads only the public Bluetooth Heart Rate Service** (`0x180D` / `0x2A37`).
  No subscription, no cloud, no vendor-proprietary protocol, no encryption
  touched. Any standards-compliant strap exposes this — including WHOOP 5.0,
  which broadcasts your heart rate on the standard channel whether or not you pay.
- **A live stress number** climbs on screen (green → amber → red) as your heart
  rate rises and your HRV drops.
- **Crosses the line → the screen goes red.**

## The stress formula (it's not magic)

WHOOP's stress algorithm is closed-source. This is an **independent** index built
from the public physiology of HRV — not a copy of anyone's algorithm:

```
stress = 100 * clamp( 0.6 * hrv_drop + 0.4 * hr_rise )

  hrv_drop = clamp(1 - RMSSD_now / RMSSD_calm)     # HRV fell vs your calm baseline
  hr_rise  = clamp((HR_now - HR_rest) / 40)        # HR rose vs your resting baseline
  RMSSD    = sqrt(mean( (RR[i+1] - RR[i])^2 ))     # standard short-window HRV
```

Stress = sympathetic up + vagal (HRV) down → heart rate up, HRV down. Everything
is normalized to **your own** rolling baseline, so it works for anyone with no
hard-coded constants. See [`stress.py`](stress.py).

**Honest caveat:** shaking your arm raises HR via *motion*, not psychological
stress, and motion adds noise to RR intervals. A rigorous stress metric needs
accelerometer data to separate exercise from stress. This is a demo-grade
approximation, not a medical device.

## Quickstart (macOS)

```bash
git clone https://github.com/kuzeze/ai-bio-alarm.git
cd ai-bio-alarm
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python monitor.py                 # or: python monitor.py --name WHOOP
```

- Put on your strap. **Turn off your phone's Bluetooth** so it doesn't hold the strap.
- macOS will ask for **Bluetooth permission** the first time — allow it.
- Sit calm for ~30s (it learns your baseline), then get your heart rate up.
- Cross the line → screen goes red. `Esc` to close. `Ctrl-C` to stop.

Options:

```bash
python monitor.py --name WHOOP                 # if your strap isn't auto-found
python monitor.py --threshold 60               # easier to trigger (default 70/100)
python monitor.py --hr 110                      # simple mode: fire on raw heart rate (most reliable for a demo)
python monitor.py --command "STOP" --reason "Step away for 5 minutes"
```

## Can it *really* lock you out?

No — and on purpose. No userland macOS app can truly imprison a machine its owner
controls (force-quit and reboot are always there; anything that could lock you out
is, by definition, ransomware). This is a **commitment device**: you hand it the
keys. The friction *is* the point, like a website blocker. `Esc` always works.

## Files

| file | what it does |
|---|---|
| `monitor.py` | reads BLE heart rate, computes stress, fires the display + overlay |
| `ble_hr.py` | scans for a strap, parses the standard HR characteristic |
| `stress.py` | the HRV + heart-rate stress index |
| `hr_display.py` | full-screen live stress number |
| `overlay.py` | full-screen red reminder |

## Credits & prior art

The WHOOP BLE reverse-engineering community made the "read your own strap" idea
possible. This project only uses the **standard** heart-rate channel, but credit
where due:

- [goose](https://github.com/b-nnett/goose) — WHOOP 5.0
- [openwhoop](https://github.com/bWanShiTong/openwhoop) · [whoomp](https://github.com/jogolden/whoomp) — WHOOP 4.0

## Disclaimer

For personal and educational use. Reads only your own device's **standard,
unencrypted** Bluetooth heart-rate broadcast — no encryption is circumvented and
no proprietary data is redistributed. Not affiliated with WHOOP. Not a medical
device; don't make health decisions from it.

## License

[MIT](LICENSE)
