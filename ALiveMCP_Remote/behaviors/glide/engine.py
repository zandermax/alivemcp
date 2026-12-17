"""
Glide engine: runs tempo-synced macro sweeps on Live's main thread.

Called once per update_display() tick. The behavior host rescans the shared
Set index every 2 s; when its generation changes Glide rebuilds its pairs (so
new or deleted racks are picked up), then for each pair it watches the trigger
macro and moves the target macro towards its min (off) or max (on). No
listeners are used: polling a handful of values per tick is cheap and avoids
"Changes cannot be triggered by notifications" entirely.
"""

from .scanner import GLIDE_PATTERN, NAME, pairs_from_matches


class _GlideState:
    __slots__ = ("last_on", "pos", "ramp_from", "ramp_to", "ramp_start", "ramp_dur")

    def __init__(self, on, pos):
        self.last_on = on
        self.pos = pos
        self.ramp_from = pos
        self.ramp_to = pos
        self.ramp_start = 0.0
        self.ramp_dur = None  # None = not ramping


def _is_on(param):
    return param.value > (param.min + param.max) / 2.0


def _normalized(param):
    span = param.max - param.min
    if span == 0:
        return 0.0
    return min(1.0, max(0.0, (param.value - param.min) / span))


def _write(param, pos):
    if not getattr(param, "is_enabled", True):
        return
    value = param.min + (param.max - param.min) * pos
    value = min(param.max, max(param.min, value))
    if abs(param.value - value) > 1e-6:
        param.value = value


def _state_name(state):
    """Describe a pair's state: rest, engaged, engaging or releasing."""
    if state.ramp_dur is not None:
        return "engaging" if state.ramp_to >= 1.0 else "releasing"
    return "engaged" if state.last_on else "rest"


class GlideEngine:
    """Polls Glide triggers and sweeps their targets over a number of bars."""

    NAME = NAME
    USES_SERVICES = True
    SUMMARY = "Toggling a rack macro named Glide sweeps the next macro over a number of bars."
    SETUP = [
        "Put the effect in a rack. Name a macro Glide; the macro after it is the target.",
        "Map the target macro to the parameter. Mapping Min = rest (off), Max = engaged (on).",
        "MIDI-map a toggle pad to the Glide macro.",
        "Timing in the name: Glide = 2 bars on / 1 bar off; Glide 4 = 4/4; Glide 2/0.5 = 2 on / 0.5 off; 0 = instant (Glide 1/0).",
    ]
    CONTROLS = [
        {
            "macro": "Glide…",
            "role": "trigger: on sweeps the target to max, off sweeps it back to min",
        },
        {
            "macro": "next macro",
            "role": "target: moved by the sweep; its mapping sets range and direction",
        },
    ]

    def __init__(self, song, log, services):
        self.song = song
        self._log = log
        self.services = services
        self._index = services.set_index
        self._index.register(NAME, GLIDE_PATTERN)
        self._seen_generation = None
        self._pairs = []
        self._states = {}

    @property
    def pairs(self):
        return list(self._pairs)

    def describe(self):
        """Static description plus how many instances are currently active."""
        return {
            "name": self.NAME,
            "summary": self.SUMMARY,
            "setup": list(self.SETUP),
            "controls": [dict(c) for c in self.CONTROLS],
            "active_count": len(self._pairs),
        }

    def rescan(self):
        """Pick up the Set index's latest matches (the host has just rescanned it)."""
        self._sync()

    def instances(self):
        """One JSON-ready record per active Glide pair."""
        records = []
        for pair in self._pairs:
            state = self._states.get(pair.key)
            if state is None:
                continue
            records.append(
                {
                    "behavior": self.NAME,
                    "track": dict(pair.track),
                    "device": {"name": pair.rack_name, "path": pair.device_path},
                    "trigger": str(pair.trigger.name),
                    "target": str(pair.target.name),
                    "settings": {"on_bars": pair.down_bars, "off_bars": pair.up_bars},
                    "state": _state_name(state),
                    "position": round(state.pos, 4),
                }
            )
        return records

    def tick(self):
        now = self.services.clock.wall_now()
        self._sync()
        for pair in list(self._pairs):
            try:
                self._step(pair, now)
            except Exception as e:  # object deleted mid-session, etc.
                self._pairs.remove(pair)
                self._states.pop(pair.key, None)
                self._log(f"Glide dropped '{pair.label}': {e}")

    def _sync(self):
        if self._index.generation == self._seen_generation:
            return
        self._seen_generation = self._index.generation
        try:
            pairs = pairs_from_matches(self._index.matches(NAME))
            states = {}
            for pair in pairs:
                state = self._states.get(pair.key)
                if state is None:
                    state = _GlideState(_is_on(pair.trigger), _normalized(pair.target))
                states[pair.key] = state
        except Exception as e:
            self._log("Glide scan failed: " + str(e))
            return
        if set(states) != set(self._states):
            self._log("Glide: {} pair(s): {}".format(len(pairs), ", ".join(p.label for p in pairs)))
        self._pairs = pairs
        self._states = states

    def _step(self, pair, now):
        state = self._states[pair.key]
        on = _is_on(pair.trigger)
        if on != state.last_on:
            state.last_on = on
            self._start_ramp(pair, state, 1.0 if on else 0.0, now)
        if state.ramp_dur is None:
            state.pos = _normalized(pair.target)  # follow manual tweaks while idle
            return
        # A zero-length ramp (0 bars) completes on the tick that starts it
        progress = 1.0 if state.ramp_dur <= 0 else (now - state.ramp_start) / state.ramp_dur
        if progress >= 1.0:
            state.pos = state.ramp_to
            state.ramp_dur = None
        else:
            state.pos = state.ramp_from + (state.ramp_to - state.ramp_from) * progress
        _write(pair.target, state.pos)

    def _start_ramp(self, pair, state, to, now):
        bars = pair.down_bars if to >= 1.0 else pair.up_bars
        duration = bars * self._bar_seconds() * abs(to - state.pos)
        state.ramp_from = state.pos
        state.ramp_to = to
        state.ramp_start = now
        state.ramp_dur = max(duration, 0.0)

    def _bar_seconds(self):
        tempo = float(self.song.tempo) or 120.0
        numerator = float(self.song.signature_numerator) or 4.0
        denominator = float(self.song.signature_denominator) or 4.0
        return numerator * (4.0 / denominator) * 60.0 / tempo
