"""
Behavior host: owns one instance of every registered behavior and ticks them on Live's main thread.

A failing behavior never stops the others; repeated identical errors are logged once.
"""

from .registry import BEHAVIOR_TYPES


class BehaviorHost:
    """Runs every registered custom behavior and answers questions about them."""

    def __init__(self, song, log, behavior_types=BEHAVIOR_TYPES):
        self._log = log
        self._behaviors = [cls(song, log) for cls in behavior_types]
        self._last_error = {}

    @property
    def behaviors(self):
        return list(self._behaviors)

    def tick(self):
        """Advance every behavior by one tick. Main thread only (update_display)."""
        for behavior in self._behaviors:
            try:
                behavior.tick()
                self._last_error.pop(behavior.NAME, None)
            except Exception as e:
                message = str(e)
                if self._last_error.get(behavior.NAME) != message:
                    self._last_error[behavior.NAME] = message
                    self._log(f"Behavior '{behavior.NAME}' error: {message}")

    def describe(self):
        """Static description of every registered behavior, with its active count."""
        return [behavior.describe() for behavior in self._behaviors]

    def active(self, rescan=True):
        """Every active behavior instance in the Set; rescans first so the answer is current."""
        records = []
        for behavior in self._behaviors:
            if rescan:
                behavior.rescan()
            records.extend(behavior.instances())
        return records
