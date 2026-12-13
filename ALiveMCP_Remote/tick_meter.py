"""
Tick meter: measures how often Live actually calls update_display().

Keeps the timestamps of the most recent ticks so tools can report the real rate,
which bounds how smoothly script-driven parameter changes (such as Glide) can move.
"""

import time
from collections import deque

WINDOW_TICKS = 200


class TickMeter:
    """Rolling record of update_display() timestamps."""

    def __init__(self, clock=time.time, window=WINDOW_TICKS):
        self._clock = clock
        self._stamps = deque(maxlen=window)

    def mark(self):
        """Record one tick. Main thread only (update_display)."""
        self._stamps.append(self._clock())

    def stats(self):
        """Rate and interval figures over the recorded window, or None with fewer than 2 ticks."""
        stamps = list(self._stamps)
        if len(stamps) < 2:
            return None
        intervals = [b - a for a, b in zip(stamps, stamps[1:])]
        span = stamps[-1] - stamps[0]
        mean = span / len(intervals)
        return {
            "ticks_per_second": round(len(intervals) / span, 2) if span > 0 else None,
            "mean_interval_ms": round(mean * 1000, 1),
            "min_interval_ms": round(min(intervals) * 1000, 1),
            "max_interval_ms": round(max(intervals) * 1000, 1),
            "samples": len(stamps),
            "window_seconds": round(span, 2),
            "seconds_since_last_tick": round(self._clock() - stamps[-1], 2),
        }
