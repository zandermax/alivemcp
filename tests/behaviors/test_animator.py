"""Tests for the shared Animator service (pure Python fakes, no Live needed)."""

from ALiveMCP_Remote.behaviors.services.animator import Animator


class Param:
    def __init__(self, value=0.0, lo=0.0, hi=100.0):
        self.value, self.min, self.max = value, lo, hi
        self.is_enabled = True
        self.writes = 0

    def __setattr__(self, name, value):
        if name == "value" and "writes" in self.__dict__:
            self.__dict__["writes"] += 1
        super().__setattr__(name, value)


class Dead:
    min, max = 0.0, 1.0

    @property
    def value(self):
        raise RuntimeError("dead")


class Wall:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def _animator():
    wall = Wall()
    return Animator(wall=wall), wall


def test_linear_ramp_and_completion():
    anim, wall = _animator()
    param = Param()
    anim.set_target("k", param, 1.0, 4.0)
    anim.tick()
    assert param.value == 0.0
    wall.t = 1.0
    anim.tick()
    assert abs(param.value - 25.0) < 1e-9
    wall.t = 4.0
    anim.tick()
    assert param.value == 100.0
    assert anim.state("k")["ramping"] is False


def test_reversal_starts_from_current_position():
    anim, wall = _animator()
    param = Param()
    anim.set_target("k", param, 1.0, 4.0)
    wall.t = 2.0
    anim.tick()  # halfway
    anim.set_target("k", param, 0.0, 1.0)
    assert anim.state("k")["from"] == 0.5
    wall.t = 2.5
    anim.tick()
    assert abs(param.value - 25.0) < 1e-9


def test_zero_duration_and_snap_complete_on_starting_tick():
    anim, wall = _animator()
    a, b = Param(), Param()
    anim.set_target("a", a, 1.0, 0.0)
    anim.set_target("b", b, 1.0, 8.0, snap=True)
    anim.tick()
    assert a.value == 100.0 and b.value == 100.0
    assert anim.state("b")["duration"] == 0.0


def test_pending_start_writes_nothing_and_follows_until_start():
    anim, wall = _animator()
    param = Param()
    anim.set_target("k", param, 1.0, 2.0, start_at=5.0)
    wall.t = 1.0
    anim.tick()
    assert anim.state("k")["pending"] is True
    param.value = 50.0  # manual tweak while waiting
    wall.t = 4.9
    anim.tick()
    assert param.writes == 1 and anim.state("k")["from"] == 0.5
    wall.t = 6.0
    anim.tick()
    assert abs(param.value - 75.0) < 1e-9
    assert anim.state("k")["pending"] is False


def test_back_dated_start_catches_up():
    anim, wall = _animator()
    param = Param()
    wall.t = 10.0
    anim.set_target("k", param, 1.0, 4.0, start_at=9.0)
    anim.tick()
    assert abs(param.value - 25.0) < 1e-9


def test_idle_follows_manual_moves_without_writing():
    anim, wall = _animator()
    param = Param()
    anim.set_target("k", param, 1.0, 0.0)
    anim.tick()
    param.value = 30.0
    writes = param.writes
    anim.tick()
    assert anim.state("k")["position"] == 0.3
    assert param.writes == writes


def test_disabled_clamped_and_change_only_writes():
    anim, wall = _animator()
    disabled = Param()
    disabled.is_enabled = False
    anim.set_target("d", disabled, 1.0, 0.0)
    clamped = Param(value=10.0, lo=10.0, hi=20.0)
    anim.set_target("c", clamped, 7.0, 0.0)  # target clamped to 1.0
    same = Param(value=100.0)
    anim.set_target("s", same, 1.0, 0.0)
    anim.tick()
    assert disabled.value == 0.0 and disabled.writes == 0
    assert clamped.value == 20.0
    assert same.writes == 0


def test_dead_parameter_dropped_without_stopping_others():
    logs = []
    wall = Wall()
    anim = Animator(wall=wall, log=logs.append)
    alive = Param()
    anim.set_target("alive", alive, 1.0, 0.0)
    anim.set_target("dead", Param(), 1.0, 1.0)
    anim._ramps["dead"].param = Dead()
    assert anim.tick() == ["dead"]
    assert alive.value == 100.0
    assert anim.state("dead") is None
    assert len(logs) == 1 and "dead" in logs[0]


def test_cancel_and_retain():
    anim, wall = _animator()
    param = Param()
    anim.set_target("k", param, 1.0, 4.0)
    wall.t = 1.0
    anim.tick()
    anim.cancel("k")
    wall.t = 3.0
    anim.tick()
    assert abs(param.value - 25.0) < 1e-9
    anim.set_target("other", Param(), 1.0, 1.0)
    anim.retain(["other"])
    assert anim.state("k") is None
    assert anim.state("other") is not None
    assert anim.state("missing") is None
