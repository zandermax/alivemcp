"""
Diagnostic tools about the Remote Script itself, such as its real tick rate.

Reads the TickMeter that ALiveMCP attaches as self._tick_meter.
"""


class DiagnosticsToolsMixin:
    def get_tick_rate(self):
        """Measure how often Live calls the script's update_display() tick

        See Also:
            Wiki: docs/wiki/tools/get_tick_rate.md

        Args:
            None.

        Returns:
            {"ok", "ticks_per_second", "mean_interval_ms", "min_interval_ms", "max_interval_ms",
            "samples", "window_seconds", "seconds_since_last_tick"} over the last ticks.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        meter = getattr(self, "_tick_meter", None)
        if meter is None:
            return {"ok": False, "error": "Tick meter is not running in this script instance"}
        try:
            stats = meter.stats()
            if stats is None:
                return {"ok": False, "error": "Not enough ticks recorded yet; try again shortly"}
            return dict(stats, ok=True)
        except Exception as e:
            return {"ok": False, "error": str(e)}
