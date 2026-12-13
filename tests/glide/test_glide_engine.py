"""Tests for the Glide scanner and engine (pure Python fakes, no Live needed)."""

from ALiveMCP_Remote.glide.engine import GlideEngine
from ALiveMCP_Remote.glide.scanner import find_glide_pairs, parse_glide_name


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
    engine = GlideEngine(song, lambda msg: None, clock=clock)
    engine.tick()
    return engine, trigger, target, clock


def test_parse_glide_name():
    assert parse_glide_name("Glide") == (2.0, 1.0)
    assert parse_glide_name("glide 4") == (4.0, 4.0)
    assert parse_glide_name("Glide 2/0.5") == (2.0, 0.5)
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

    class Dead:
        name = "Glide"

        @property
        def value(self):
            raise RuntimeError("dead")

    engine._pairs[0].trigger = Dead()
    engine.tick()
    assert engine.pairs == []
