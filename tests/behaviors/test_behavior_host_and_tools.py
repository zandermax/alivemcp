"""Tests for the behavior host and the list_behaviors / get_active_behaviors tools."""

import re

from ALiveMCP_Remote.behaviors.host import BehaviorHost


def _record(kind, index, name):
    return {
        "behavior": "fake",
        "track": {"kind": kind, "index": index, "name": name},
        "device": {"name": "Rack", "path": "0"},
        "trigger": "T",
        "target": "X",
        "settings": {},
        "state": "rest",
        "position": 0.0,
    }


class FakeBehavior:
    NAME = "fake"
    records = []

    def __init__(self, song, log):
        self.ticks = 0
        self.rescans = 0
        self.fail = None

    def tick(self):
        self.ticks += 1
        if self.fail:
            raise RuntimeError(self.fail)

    def describe(self):
        return {"name": self.NAME, "summary": "s", "setup": [], "controls": [], "active_count": 0}

    def rescan(self):
        self.rescans += 1

    def instances(self):
        return list(self.records)


def _host(records, logs=None):
    FakeBehavior.records = records
    return BehaviorHost(None, (logs if logs is not None else []).append, (FakeBehavior,))


def test_host_ticks_and_logs_repeated_error_once():
    logs = []
    host = _host([], logs)
    host.behaviors[0].fail = "boom"
    host.tick()
    host.tick()
    assert host.behaviors[0].ticks == 2
    assert len(logs) == 1 and "boom" in logs[0]


def test_host_active_rescans_first():
    host = _host([_record("track", 0, "A")])
    assert len(host.active()) == 1
    assert host.behaviors[0].rescans == 1


class OtherFake(FakeBehavior):
    NAME = "other"


class ServiceFake(FakeBehavior):
    NAME = "svc"
    USES_SERVICES = True

    def __init__(self, song, log, services):
        super().__init__(song, log)
        self.services = services
        services.set_index.register("glide", re.compile(r"^glide\b", re.I))


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class CountingIndex:
    def __init__(self, fail=None):
        self.rescans, self.fail, self.patterns = 0, fail, {"glide": None}

    def rescan(self):
        self.rescans += 1
        if self.fail:
            raise RuntimeError(self.fail)


def test_one_failing_behavior_does_not_stop_another():
    host = BehaviorHost(None, [].append, (FakeBehavior, OtherFake))
    host.behaviors[0].fail = "boom"
    host.tick()
    assert [b.ticks for b in host.behaviors] == [1, 1]


def test_service_behaviors_share_set_index_and_get_own_watcher():
    host = BehaviorHost(None, [].append, (FakeBehavior, ServiceFake, ServiceFake))
    plain, svc_a, svc_b = host.behaviors
    assert not hasattr(plain, "services")
    assert svc_a.services.set_index is host.set_index is svc_b.services.set_index
    assert svc_a.services.triggers is not svc_b.services.triggers
    assert set(host.set_index.patterns) == {"glide"}


def test_services_share_clock_with_injected_wall_and_own_animator():
    clock = Clock()
    clock.t = 7.0
    host = BehaviorHost(None, [].append, (ServiceFake, ServiceFake), clock=clock)
    svc_a, svc_b = (b.services for b in host.behaviors)
    assert svc_a.clock is host.clock is svc_b.clock
    assert host.clock.wall_now() == 7.0
    assert svc_a.animator is not svc_b.animator
    svc_a.animator.set_target(
        "k", type("P", (), {"value": 0.0, "min": 0.0, "max": 1.0})(), 1.0, 2.0
    )
    assert svc_a.animator.state("k")["start_at"] == 7.0


def test_set_index_rescans_on_timer_and_on_active():
    clock = Clock()
    host = BehaviorHost(None, [].append, (ServiceFake,), clock=clock)
    host.set_index = index = CountingIndex()
    host.tick()
    clock.t = 1.9
    host.tick()
    assert index.rescans == 1
    clock.t = 2.0
    host.tick()
    assert index.rescans == 2
    host.active()
    host.active(rescan=False)
    assert index.rescans == 3


def test_set_index_walk_skipped_without_patterns():
    host = _host([])
    host.set_index = index = CountingIndex()
    index.patterns = {}
    host.tick()
    host.active()
    assert index.rescans == 0


def test_set_index_failure_logged_once_and_behaviors_still_tick():
    logs, clock = [], Clock()
    host = BehaviorHost(None, logs.append, (FakeBehavior,), clock=clock)
    host.set_index = CountingIndex(fail="scan broke")
    host.tick()
    clock.t = 5.0
    host.tick()
    assert host.behaviors[0].ticks == 2
    assert len(logs) == 1 and "scan broke" in logs[0]


def test_list_behaviors(tools):
    tools._behavior_host = _host([])
    result = tools.list_behaviors()
    assert result["ok"] is True
    assert result["count"] == 1
    assert result["behaviors"][0]["name"] == "fake"


def test_get_active_behaviors_song_scope_groups_by_track(tools):
    tools._behavior_host = _host(
        [_record("track", 1, "Top"), _record("return", 0, "Rev"), _record("track", 1, "Top")]
    )
    result = tools.get_active_behaviors()
    assert result["scope"] == "song"
    assert result["count"] == 3
    assert [g["track"]["name"] for g in result["tracks"]] == ["Top", "Rev"]
    assert len(result["tracks"][0]["behaviors"]) == 2


def test_get_active_behaviors_track_scope_ignores_return_tracks(tools):
    tools._behavior_host = _host([_record("track", 0, "A"), _record("return", 0, "Rev")])
    result = tools.get_active_behaviors(track_index=0)
    assert result["scope"] == "track"
    assert result["count"] == 1
    assert result["behaviors"][0]["track"]["name"] == "A"


def test_tools_without_host(tools):
    assert tools.list_behaviors()["ok"] is False
    assert tools.get_active_behaviors()["ok"] is False


def test_script_wires_host_into_tools(c_instance):
    from unittest.mock import patch

    from ALiveMCP_Remote import ALiveMCP

    with patch("ALiveMCP_Remote.socket.socket"), patch("ALiveMCP_Remote.threading.Thread"):
        script = ALiveMCP(c_instance)
    assert script.tools._behavior_host is script.behaviors
    script.update_display()
