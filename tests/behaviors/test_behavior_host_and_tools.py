"""Tests for the behavior host and the list_behaviors / get_active_behaviors tools."""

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
