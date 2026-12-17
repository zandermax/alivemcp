"""
Trigger watcher: polls trigger parameters and reports on/off edges.

Pure polling, once per update_display() tick (~100 ms): no Live listeners, so
behaviors never hit "Changes cannot be triggered by notifications" and a
pending quantized start can simply be replaced on the next edge. A parameter
is "on" when its value is above the middle of its range. Main thread only.
"""


def is_on(param):
    return param.value > (param.min + param.max) / 2.0


class TriggerWatcher:
    """Remembers each watched trigger's on-state and emits edges when it changes."""

    def __init__(self, log=None):
        self._log = log or (lambda message: None)
        self._params = {}
        self._states = {}

    def watch(self, key, parameter):
        """Watch `parameter` under `key`; re-watching a key keeps its last state.

        A new key's state is read now (silently), so a change before the next tick is an edge.
        """
        self._params[key] = parameter
        if key not in self._states:
            try:
                self._states[key] = is_on(parameter)
            except Exception:
                pass  # tick() drops and logs it

    def retain(self, keys):
        """Forget every key not in `keys` (call after a rescan)."""
        keep = set(keys)
        for key in [k for k in self._params if k not in keep]:
            self._params.pop(key, None)
            self._states.pop(key, None)

    def is_on(self, key):
        """Last read on-state for `key`, or None before its first read."""
        return self._states.get(key)

    def tick(self):
        """Read every trigger once; return [(key, "on"|"off")] for changed ones."""
        edges = []
        for key, param in list(self._params.items()):
            try:
                on = is_on(param)
            except Exception as e:  # object deleted mid-session, etc.
                self._params.pop(key, None)
                self._states.pop(key, None)
                self._log(f"Trigger '{key}' dropped: {e}")
                continue
            previous = self._states.get(key)
            self._states[key] = on
            if previous is not None and previous != on:
                edges.append((key, "on" if on else "off"))
        return edges
