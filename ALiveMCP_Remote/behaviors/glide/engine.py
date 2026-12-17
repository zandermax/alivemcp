"""
Glide engine: runs tempo-synced macro sweeps on Live's main thread.

Called once per update_display() tick. The behavior host rescans the shared
Set index every 2 s; when its generation changes Glide rebuilds its pairs (so
new or deleted racks are picked up), then for each pair it watches the trigger
macro and moves the target macro towards its min (off) or max (on). No
listeners are used: polling a handful of values per tick is cheap and avoids
"Changes cannot be triggered by notifications" entirely.
"""

from ..services.animator import normalized
from ..services.trigger_watcher import is_on
from .scanner import GLIDE_PATTERN, NAME, pairs_from_matches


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
            try:
                state, position = self._state(pair)
            except Exception:  # deleted since the last tick; dropped on the next one
                continue
            records.append(
                {
                    "behavior": self.NAME,
                    "track": dict(pair.track),
                    "device": {"name": pair.rack_name, "path": pair.device_path},
                    "trigger": str(pair.trigger.name),
                    "target": str(pair.target.name),
                    "settings": {"on_bars": pair.down_bars, "off_bars": pair.up_bars},
                    "state": state,
                    "position": round(position, 4),
                }
            )
        return records

    def _state(self, pair):
        """(state name, position): rest, engaged, engaging or releasing."""
        ramp = self.services.animator.state(pair.key)
        if ramp is not None and ramp["ramping"]:
            return ("engaging" if ramp["to"] >= 1.0 else "releasing"), ramp["position"]
        on = self.services.triggers.is_on(pair.key)
        if on is None:
            on = is_on(pair.trigger)
        position = ramp["position"] if ramp is not None else normalized(pair.target)
        return ("engaged" if on else "rest"), position

    def tick(self):
        now = self.services.clock.wall_now()
        self._sync()
        triggers = self.services.triggers
        edges = triggers.tick()
        for pair in list(self._pairs):
            if triggers.is_on(pair.key) is None:  # trigger deleted mid-session, etc.
                self._drop(pair, "trigger unavailable")
        by_key = {pair.key: pair for pair in self._pairs}
        for key, edge in edges:
            pair = by_key.get(key)
            if pair is None:
                continue
            try:
                self._start_ramp(pair, 1.0 if edge == "on" else 0.0, now)
            except Exception as e:  # target deleted mid-session, etc.
                self._drop(pair, e)
        # A zero-length ramp (0 bars) completes on the tick that starts it
        for key in self.services.animator.tick(now):
            pair = by_key.get(key)
            if pair is not None and pair in self._pairs:
                self._drop(pair, "target unavailable")

    def _drop(self, pair, reason):
        self._pairs.remove(pair)
        keys = [p.key for p in self._pairs]
        self.services.triggers.retain(keys)
        self.services.animator.retain(keys)
        self._log(f"Glide dropped '{pair.label}': {reason}")

    def _sync(self):
        if self._index.generation == self._seen_generation:
            return
        self._seen_generation = self._index.generation
        try:
            pairs = pairs_from_matches(self._index.matches(NAME))
        except Exception as e:
            self._log("Glide scan failed: " + str(e))
            return
        keys = [pair.key for pair in pairs]
        if set(keys) != {pair.key for pair in self._pairs}:
            self._log("Glide: {} pair(s): {}".format(len(pairs), ", ".join(p.label for p in pairs)))
        triggers = self.services.triggers
        for pair in pairs:
            triggers.watch(pair.key, pair.trigger)
        triggers.retain(keys)
        self.services.animator.retain(keys)
        self._pairs = pairs

    def _start_ramp(self, pair, to, now):
        state = self.services.animator.state(pair.key)
        if state is not None and state["ramping"] and not state["pending"]:
            pos = state["position"]
        else:
            pos = normalized(pair.target)
        bars = pair.down_bars if to >= 1.0 else pair.up_bars
        duration = bars * self.services.clock.bar_length_seconds * abs(to - pos)
        self.services.animator.set_target(pair.key, pair.target, to, duration, start_at=now)
