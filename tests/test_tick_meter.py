"""Tests for the tick meter and the get_tick_rate tool."""

from ALiveMCP_Remote.tick_meter import TickMeter


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def _meter(intervals):
    clock = Clock()
    meter = TickMeter(clock=clock)
    meter.mark()
    for dt in intervals:
        clock.t += dt
        meter.mark()
    return meter, clock


def test_stats_need_two_ticks():
    meter, _ = _meter([])
    assert meter.stats() is None


def test_stats_report_rate_and_intervals():
    meter, clock = _meter([0.1, 0.1, 0.1, 0.2])
    clock.t += 0.05
    stats = meter.stats()
    assert stats["ticks_per_second"] == 8.0
    assert stats["mean_interval_ms"] == 125.0
    assert stats["min_interval_ms"] == 100.0
    assert stats["max_interval_ms"] == 200.0
    assert stats["samples"] == 5
    assert stats["seconds_since_last_tick"] == 0.05


def test_window_is_bounded():
    clock = Clock()
    meter = TickMeter(clock=clock, window=3)
    for _ in range(10):
        clock.t += 0.1
        meter.mark()
    assert meter.stats()["samples"] == 3


def test_get_tick_rate_tool(tools):
    assert tools.get_tick_rate()["ok"] is False
    tools._tick_meter, _ = _meter([])
    assert tools.get_tick_rate()["ok"] is False
    tools._tick_meter, _ = _meter([0.1, 0.1])
    result = tools.get_tick_rate()
    assert result["ok"] is True
    assert result["ticks_per_second"] == 10.0


def test_update_display_marks_ticks(c_instance):
    from unittest.mock import patch

    from ALiveMCP_Remote import ALiveMCP

    with patch("ALiveMCP_Remote.socket.socket"), patch("ALiveMCP_Remote.threading.Thread"):
        script = ALiveMCP(c_instance)
    script.update_display()
    script.update_display()
    assert script.tools._tick_meter is script.tick_meter
    assert script.tick_meter.stats()["samples"] == 2
