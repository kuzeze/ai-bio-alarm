"""Read heart rate + RR intervals from any standard BLE heart-rate strap.

Uses ONLY the public Bluetooth SIG Heart Rate Service (0x180D) and Heart Rate
Measurement characteristic (0x2A37). Works with WHOOP 5.0, Polar, Garmin, and
any standards-compliant strap. No device-proprietary protocol — this is the
public GATT spec, reimplemented from the specification.
"""
from __future__ import annotations

from bleak import BleakScanner

HR_SERVICE = "0000180d-0000-1000-8000-00805f9b34fb"       # standard Heart Rate Service
HR_MEASUREMENT = "00002a37-0000-1000-8000-00805f9b34fb"   # standard Heart Rate Measurement


def parse_hr_measurement(data: bytes):
    """Parse a standard BLE Heart Rate Measurement -> (bpm, [rr_ms, ...]).

    Format per Bluetooth SIG GATT spec:
      byte 0 = flags (bit0: 0=uint8 HR / 1=uint16 HR; bit4: RR intervals present)
      then HR value, then optional RR intervals (uint16, units of 1/1024 s).
    """
    if not data:
        return None
    flags = data[0]
    hr_is_16bit = flags & 0x01
    rr_present = (flags >> 4) & 0x01
    i = 1
    if hr_is_16bit:
        bpm = int.from_bytes(data[i:i + 2], "little")
        i += 2
    else:
        bpm = data[i]
        i += 1
    rr_ms = []
    if rr_present:
        while i + 1 < len(data):
            raw = int.from_bytes(data[i:i + 2], "little")
            i += 2
            rr_ms.append(raw * 1000.0 / 1024.0)   # 1/1024 s -> ms
    return bpm, rr_ms


async def find_strap(name_hint: str | None = None, timeout: float = 15.0):
    """Scan for a device advertising the standard Heart Rate Service.

    Optionally also match by name prefix (e.g. "WHOOP"), since some straps expose
    0x180D in GATT without advertising it.
    """
    def match(dev, adv):
        uuids = [u.lower() for u in (adv.service_uuids or [])]
        if HR_SERVICE in uuids:
            return True
        if name_hint and (dev.name or "").upper().startswith(name_hint.upper()):
            return True
        return False

    return await BleakScanner.find_device_by_filter(match, timeout=timeout)
