"""
Behavior host: owns one instance of every registered behavior and ticks them on Live's main thread.

The host also owns the shared services (Set index, trigger watchers) and hands them to behaviors
that declare USES_SERVICES = True. A failing behavior never stops the others; repeated identical
errors are logged once.
"""

import time

from .registry import BEHAVIOR_TYPES
from .services.animator import Animator
from .services.clock import Clock
from .services.set_index import SetIndex
from .services.trigger_watcher import TriggerWatcher

RESCAN_SECONDS = 2.0


class Services:
    """What a service-using behavior receives: the shared Set index and clock, plus its own
    trigger watcher and animator."""

    def __init__(self, set_index, clock, wall, log):
        self.set_index = set_index
        self.clock = clock
        self.log = log
        self.triggers = TriggerWatcher(log)
        self.animator = Animator(wall=wall, log=log)


class BehaviorHost:
    """Runs every registered custom behavior and answers questions about them."""

    def __init__(self, song, log, behavior_types=BEHAVIOR_TYPES, clock=time.time):
        self._log = log
        self._clock = clock
        self._next_scan = 0.0
        self._last_error = {}
        self.set_index = SetIndex(song)
        self.clock = Clock(song, wall=clock)
        self._behaviors = [self._build(cls, song) for cls in behavior_types]

    def _build(self, cls, song):
        if getattr(cls, "USES_SERVICES", False):
            services = Services(self.set_index, self.clock, self._clock, self._log)
            return cls(song, self._log, services)
        return cls(song, self._log)

    @property
    def behaviors(self):
        return list(self._behaviors)

    def tick(self):
        """Advance every behavior by one tick. Main thread only (update_display)."""
        now = self._clock()
        if now >= self._next_scan:
            self._next_scan = now + RESCAN_SECONDS
            self._rescan_set()
        for behavior in self._behaviors:
            self._guard(behavior.NAME, behavior.tick)

    def _rescan_set(self):
        if self.set_index.patterns:
            self._guard("set index", self.set_index.rescan)

    def _guard(self, name, call):
        try:
            call()
            self._last_error.pop(name, None)
        except Exception as e:
            message = str(e)
            if self._last_error.get(name) != message:
                self._last_error[name] = message
                self._log(f"Behavior '{name}' error: {message}")

    def describe(self):
        """Static description of every registered behavior, with its active count."""
        return [behavior.describe() for behavior in self._behaviors]

    def active(self, rescan=True):
        """Every active behavior instance in the Set; rescans first so the answer is current."""
        records = []
        if rescan:
            self._next_scan = self._clock() + RESCAN_SECONDS
            self._rescan_set()
        for behavior in self._behaviors:
            if rescan:
                behavior.rescan()
            records.extend(behavior.instances())
        return records
