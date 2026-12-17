"""Tests for the Glide scanner and engine (pure Python fakes, no Live needed)."""

from ALiveMCP_Remote.behaviors.glide.engine import GlideEngine
from ALiveMCP_Remote.behaviors.glide.scanner import find_glide_pairs, parse_glide_name
from ALiveMCP_Remote.behaviors.host import BehaviorHost


class Param:
    def __init__(self, name, value=0.0, lo=0.0, hi=127.0):
        self.name, self.value, self.min, self.max = name, value, lo, hi
        self.is_enabled = True


class Rack:
    can_have_chains = True

    def __init__(self, params, name="Audio Effect Rack"):
        self.name = name
        self.parameters = [Param("Device On", 1.0, 0.0, 1.0)] + params
        self.chains = []
        self.return_chains = []


class Track:
    def __init__(self, devices, name="Top Drums"):
        self.name, self.devices = name, devices


class Song:
    def __init__(self, tracks, tempo=120.0):
        self.tracks, self.return_tracks, self.master_track = tracks, [], None
        self.tempo, self.signature_numerator, self.signature_denominator = tempo, 4, 4


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def _setup(trigger_name="Glide 2/1"):
    trigger, target = Param(trigger_name), Param("Freq")
    song = Song([Track([Rack([trigger, target])])])
    clock = Clock()
    host = BehaviorHost(song, lambda msg: None, (GlideEngine,), clock=clock)
    engine = host.behaviors[0]
    host.tick()
    return engine, trigger, target, clock


def test_parse_glide_name():
    assert parse_glide_name("Glide") == (2.0, 1.0)
    assert parse_glide_name("glide 4") == (4.0, 4.0)
    assert parse_glide_name("Glide 2/0.5") == (2.0, 0.5)
    assert parse_glide_name("Glide 1/0") == (1.0, 0.0)
    assert parse_glide_name("Glide 0/2") == (0.0, 2.0)
    assert parse_glide_name("Glide 0") == (0.0, 0.0)
    assert parse_glide_name("Gliders") is None
    assert parse_glide_name("Macro 1") is None
    assert parse_glide_name(None) is None


def test_scanner_finds_pair_in_nested_chain():
    inner = Rack([Param("Glide"), Param("Cutoff")], name="Inner")
    outer = Rack([Param("Macro 1")], name="Outer")
    outer.chains = [type("Chain", (), {"devices": [inner]})()]
    pairs = find_glide_pairs(Song([Track([outer])]))
    assert len(pairs) == 1
    assert pairs[0].target.name == "Cutoff"


def test_toggle_on_sweeps_target_up_over_bars():
    engine, trigger, target, clock = _setup()  # 120 BPM: 1 bar = 2 s, down = 4 s
    trigger.value = 127.0
    clock.t = 0.0
    engine.tick()
    clock.t = 2.0
    engine.tick()
    assert abs(target.value - 63.5) < 0.01
    clock.t = 4.0
    engine.tick()
    assert target.value == 127.0


def test_toggle_off_returns_over_up_bars():
    engine, trigger, target, clock = _setup()
    trigger.value = 127.0
    engine.tick()
    clock.t = 10.0
    engine.tick()
    trigger.value = 0.0
    engine.tick()  # ramp starts at t=10, up = 1 bar = 2 s
    clock.t = 11.0
    engine.tick()
    assert abs(target.value - 63.5) < 0.01
    clock.t = 12.0
    engine.tick()
    assert target.value == 0.0


def test_reversal_mid_ramp_starts_from_current_position():
    engine, trigger, target, clock = _setup()
    trigger.value = 127.0
    engine.tick()
    clock.t = 2.0
    engine.tick()  # halfway down
    trigger.value = 0.0
    engine.tick()  # back up over 0.5 * 2 s = 1 s
    assert abs(target.value - 63.5) < 0.01
    clock.t = 3.0
    engine.tick()
    assert target.value == 0.0


def test_idle_follows_manual_moves():
    engine, trigger, target, clock = _setup()
    target.value = 100.0
    engine.tick()
    trigger.value = 127.0
    engine.tick()
    clock.t = 100.0
    engine.tick()
    assert target.value == 127.0


def test_deleted_object_is_dropped_not_raised():
    engine, trigger, target, clock = _setup()
    del trigger.value  # reading the deleted trigger now raises
    engine.tick()
    assert engine.pairs == []


def test_instances_report_track_device_and_state():
    engine, trigger, target, clock = _setup()
    [record] = engine.instances()
    assert record["behavior"] == "glide"
    assert record["track"] == {"kind": "track", "index": 0, "name": "Top Drums"}
    assert record["device"] == {"name": "Audio Effect Rack", "path": "0"}
    assert record["trigger"] == "Glide 2/1"
    assert record["target"] == "Freq"
    assert record["settings"] == {"on_bars": 2.0, "off_bars": 1.0}
    assert record["state"] == "rest"
    trigger.value = 127.0
    engine.tick()
    assert engine.instances()[0]["state"] == "engaging"
    clock.t = 10.0
    engine.tick()
    assert engine.instances()[0]["state"] == "engaged"
    trigger.value = 0.0
    engine.tick()
    assert engine.instances()[0]["state"] == "releasing"


def test_describe_counts_active_pairs():
    engine, *_ = _setup()
    info = engine.describe()
    assert info["name"] == "glide"
    assert info["active_count"] == 1
    assert info["setup"] and info["controls"]


def test_return_and_master_tracks_are_scanned():
    song = Song([])
    song.return_tracks = [Track([Rack([Param("Glide"), Param("Send")])], name="Rev")]
    song.master_track = Track([Rack([Param("Glide"), Param("Cut")])], name="Main")
    kinds = [(p.track["kind"], p.track["index"]) for p in find_glide_pairs(song)]
    assert kinds == [("return", 0), ("master", 0)]


def test_zero_bars_is_instant_and_other_direction_still_fades():
    engine, trigger, target, clock = _setup("Glide 1/0")  # 120 BPM: on = 1 bar = 2 s
    trigger.value = 127.0
    engine.tick()
    clock.t = 1.0
    engine.tick()
    assert abs(target.value - 63.5) < 0.01  # halfway through the 1-bar fade
    clock.t = 2.0
    engine.tick()
    assert target.value == 127.0
    trigger.value = 0.0
    engine.tick()  # same tick, no time passing: 0 bars snaps straight back
    assert target.value == 0.0
    assert engine.instances()[0]["state"] == "rest"


def test_zero_bars_on_is_instant():
    engine, trigger, target, clock = _setup("Glide 0/2")
    trigger.value = 127.0
    engine.tick()
    assert target.value == 127.0
    assert engine.instances()[0]["state"] == "engaged"


def _record(state, position):
    return {
        "behavior": "glide",
        "track": {"kind": "track", "index": 0, "name": "Top Drums"},
        "device": {"name": "Audio Effect Rack", "path": "0"},
        "trigger": "Glide 2/1",
        "target": "Freq",
        "settings": {"on_bars": 2.0, "off_bars": 1.0},
        "state": state,
        "position": position,
    }


def test_full_instance_records_through_every_state():
    engine, trigger, target, clock = _setup()  # on = 4 s, off = 2 s at 120 BPM
    assert engine.instances() == [_record("rest", 0.0)]
    trigger.value = 127.0
    engine.tick()
    clock.t = 1.0
    engine.tick()
    assert engine.instances() == [_record("engaging", 0.25)]
    clock.t = 4.0
    engine.tick()
    assert engine.instances() == [_record("engaged", 1.0)]
    trigger.value = 0.0
    engine.tick()
    clock.t = 4.5
    engine.tick()
    assert engine.instances() == [_record("releasing", 0.75)]


def test_host_active_reports_glide_records():
    trigger, target = Param("Glide 2/1"), Param("Freq")
    host = BehaviorHost(Song([Track([Rack([trigger, target])])]), lambda msg: None, (GlideEngine,))
    assert host.active() == [_record("rest", 0.0)]
    assert host.describe()[0]["active_count"] == 1


def test_renaming_track_keeps_running_ramp():
    trigger, target = Param("Glide 2/1"), Param("Freq")
    track = Track([Rack([trigger, target])])
    clock = Clock()
    host = BehaviorHost(Song([track]), lambda msg: None, (GlideEngine,), clock=clock)
    host.tick()
    trigger.value = 127.0
    host.tick()
    track.name = "Renamed"
    clock.t = 2.0
    host.tick()  # periodic rescan sees the new name
    [record] = host.active()
    assert record["track"]["name"] == "Renamed"
    assert record["state"] == "engaging"
    assert abs(target.value - 63.5) < 0.01
    clock.t = 4.0
    host.tick()
    assert target.value == 127.0


def test_deleted_target_mid_ramp_is_dropped_not_raised():
    engine, trigger, target, clock = _setup()
    trigger.value = 127.0
    engine.tick()
    del target.value  # reading or writing the deleted target now raises
    clock.t = 1.0
    engine.tick()
    assert engine.pairs == []
