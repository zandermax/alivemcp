"""
Animator: moves parameters toward target positions over time, one ramp per key.

Positions are normalized 0..1 over each parameter's min..max. A ramp may start
now, in the past (back-dated, so it catches up) or in the future (pending, no
writes until then). A 0-length or snapped ramp completes on the tick that
starts it. Idle keys follow the parameter so manual tweaks are kept. Writes
happen only from tick(), only when enabled and changed. Main thread only.
"""

import time

_EPSILON = 1e-6


def normalized(param):
    span = param.max - param.min
    if span == 0:
        return 0.0
    return min(1.0, max(0.0, (param.value - param.min) / span))


def write(param, pos):
    """Write normalized `pos`, clamped, unless disabled or unchanged."""
    if not getattr(param, "is_enabled", True):
        return
    value = param.min + (param.max - param.min) * pos
    value = min(param.max, max(param.min, value))
    if abs(param.value - value) > _EPSILON:
        param.value = value


class _Ramp:
    __slots__ = ("param", "pos", "start_pos", "to", "start_at", "duration", "ramping")

    def __init__(self, param, pos):
        self.param = param
        self.pos = pos
        self.start_pos = pos
        self.to = pos
        self.start_at = 0.0
        self.duration = 0.0
        self.ramping = False


class Animator:
    """Per-key parameter ramps driven by an injected wall clock."""

    def __init__(self, wall=time.time, log=None):
        self._wall = wall
        self._log = log or (lambda message: None)
        self._ramps = {}

    def set_target(
        self, key, parameter, target_position, duration_seconds, start_at=None, snap=False
    ):
        """Ramp `key` from its current position to `target_position` (0..1)."""
        now = self._wall()
        ramp = self._ramps.get(key)
        if ramp is not None and ramp.ramping and now >= ramp.start_at and ramp.param is parameter:
            pos = ramp.pos  # reverse from where the running ramp is
        else:
            pos = normalized(parameter)
        ramp = _Ramp(parameter, pos)
        ramp.to = min(1.0, max(0.0, float(target_position)))
        ramp.start_at = now if start_at is None else start_at
        ramp.duration = 0.0 if snap else max(float(duration_seconds), 0.0)
        ramp.ramping = True
        self._ramps[key] = ramp

    def cancel(self, key):
        """Stop the ramp for `key` where it is."""
        ramp = self._ramps.get(key)
        if ramp is not None:
            ramp.ramping = False

    def retain(self, keys):
        """Forget every key not in `keys`."""
        keep = set(keys)
        for key in [k for k in self._ramps if k not in keep]:
            del self._ramps[key]

    def state(self, key):
        ramp = self._ramps.get(key)
        if ramp is None:
            return None
        return {
            "position": ramp.pos,
            "from": ramp.start_pos,
            "to": ramp.to,
            "start_at": ramp.start_at,
            "duration": ramp.duration,
            "ramping": ramp.ramping,
            "pending": ramp.ramping and self._wall() < ramp.start_at,
        }

    def tick(self, now=None):
        """Advance every ramp; return the keys dropped because their parameter failed."""
        now = self._wall() if now is None else now
        dropped = []
        for key, ramp in list(self._ramps.items()):
            try:
                self._step(ramp, now)
            except Exception as e:  # object deleted mid-session, etc.
                del self._ramps[key]
                dropped.append(key)
                self._log(f"Animator dropped '{key}': {e}")
        return dropped

    @staticmethod
    def _step(ramp, now):
        if not ramp.ramping or now < ramp.start_at:
            ramp.pos = normalized(ramp.param)  # idle or pending: follow manual tweaks
            if ramp.ramping:
                ramp.start_pos = ramp.pos
            return
        progress = 1.0 if ramp.duration <= 0 else (now - ramp.start_at) / ramp.duration
        if progress >= 1.0:
            ramp.pos = ramp.to
            ramp.ramping = False
        else:
            ramp.pos = ramp.start_pos + (ramp.to - ramp.start_pos) * progress
        write(ramp.param, ramp.pos)
