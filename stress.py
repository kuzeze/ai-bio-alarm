"""A simple, personalized stress index from heart rate + HRV.

WHOOP's stress algorithm is closed-source. This is an independent implementation
built from the public physiology of HRV — NOT a copy of WHOOP's algorithm.

Idea (this is what consumer wearables broadly do):
  - Stress = sympathetic nervous system up + parasympathetic (vagal) down.
  - On the heart that shows up as: heart rate UP and HRV DOWN.
  - HRV is measured as RMSSD (root mean square of successive RR differences),
    the standard short-window vagal marker.
  - Everything is normalized to YOUR OWN rolling baseline (resting HR, calm HRV),
    so the same code works for everyone without hard-coded constants.

      stress = 100 * clamp( 0.6 * hrv_drop + 0.4 * hr_rise )
        hrv_drop = clamp(1 - RMSSD_now / RMSSD_calm)
        hr_rise  = clamp((HR_now - HR_rest) / HR_SPAN)

Honest caveat: shaking your arm raises HR via *motion*, not psychological stress,
and motion adds artifacts to RR. A rigorous stress metric needs accelerometer data
to separate exercise from stress. This is a demo-grade approximation.
"""
from __future__ import annotations

import math
from collections import deque

HR_SPAN = 40.0           # bpm above resting that counts as "maxed"
RR_MIN, RR_MAX = 300.0, 2000.0   # plausible RR interval band (filters artifacts)


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def rmssd(rr_ms):
    """HRV: root mean square of successive RR-interval differences (ms)."""
    if len(rr_ms) < 2:
        return None
    diffs = [b - a for a, b in zip(rr_ms, rr_ms[1:])]
    return math.sqrt(sum(d * d for d in diffs) / len(diffs))


class StressEstimator:
    """Feed (hr, rr_list) over time; get a 0-100 stress index. Self-calibrating."""

    def __init__(self, window: int = 40):
        self.rr = deque(maxlen=window)
        self.hr_rest = None      # learned resting HR = lowest HR seen
        self.rmssd_calm = None   # learned calm HRV = highest RMSSD seen

    def update(self, hr, rr_ms=None):
        if rr_ms:
            for x in rr_ms:
                if RR_MIN <= x <= RR_MAX:
                    self.rr.append(x)
        if hr:
            self.hr_rest = hr if self.hr_rest is None else min(self.hr_rest, hr)

        hv = rmssd(list(self.rr)) if len(self.rr) >= 5 else None
        if hv:
            self.rmssd_calm = hv if self.rmssd_calm is None else max(self.rmssd_calm, hv)

        hr_rise = clamp((hr - self.hr_rest) / HR_SPAN) if (hr and self.hr_rest) else 0.0
        hrv_drop = clamp(1 - hv / self.rmssd_calm) if (hv and self.rmssd_calm) else 0.0

        if hv:
            stress = 100 * clamp(0.6 * hrv_drop + 0.4 * hr_rise)
        else:
            stress = 100 * hr_rise        # fall back to HR alone until HRV is available

        return {"stress": round(stress), "hr": hr, "hrv": round(hv) if hv else None}
