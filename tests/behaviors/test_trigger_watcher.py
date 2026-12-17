"""Tests for the shared TriggerWatcher service (pure Python fakes, no Live needed)."""

from ALiveMCP_Remote.behaviors.services.trigger_watcher import TriggerWatcher


class Param:
    def __init__(self, value=0.0, lo=0.0, hi=127.0):
        self.value, self.min, self.max = value, lo, hi


class Dead:
    min, max = 0.0, 1.0

    @property
    def value(self):
        raise RuntimeError("dead")


def test_first_read_is_silent_then_edges_only_on_change():
    watcher, param = TriggerWatcher(), Param()
    watcher.watch("a", param)
    assert watcher.is_on("a") is False
    assert watcher.tick() == []
    param.value = 100.0
    assert watcher.tick() == [("a", "on")]
    param.value = 120.0
    assert watcher.tick() == []
    param.value = 10.0
    assert watcher.tick() == [("a", "off")]


def test_midpoint_is_off_and_range_is_respected():
    watcher, param = TriggerWatcher(), Param(value=0.5, lo=0.0, hi=1.0)
    watcher.watch("a", param)
    watcher.tick()
    assert watcher.is_on("a") is False
    param.value = 0.51
    assert watcher.tick() == [("a", "on")]


def test_change_between_watch_and_first_tick_is_an_edge():
    watcher, param = TriggerWatcher(), Param()
    watcher.watch("a", param)
    param.value = 127.0
    assert watcher.tick() == [("a", "on")]


def test_rewatch_keeps_state_and_retain_forgets():
    watcher = TriggerWatcher()
    watcher.watch("a", Param())
    watcher.watch("b", Param())
    watcher.tick()
    watcher.watch("a", Param(127.0))  # fresh proxy after a rescan, now on
    watcher.retain(["a"])
    assert watcher.tick() == [("a", "on")]
    assert watcher.is_on("b") is None


def test_dead_parameter_is_dropped_and_logged():
    logs = []
    watcher, alive = TriggerWatcher(logs.append), Param()
    watcher.watch("dead", Dead())
    watcher.watch("alive", alive)
    watcher.tick()
    alive.value = 127.0
    assert watcher.tick() == [("alive", "on")]
    assert watcher.is_on("dead") is None
    assert len(logs) == 1 and "dead" in logs[0]
