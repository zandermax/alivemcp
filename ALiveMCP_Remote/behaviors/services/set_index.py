"""
Set index: one read-only walk of the Live set that finds rack macros by name.

Behaviors register a compiled macro-name pattern; each rescan walks every
regular, return and master track once, recursing into rack chains, and returns
the matching trigger macros with the macro directly after each one (the target).
Name parsing stays with the behavior. Main thread only.
"""


def all_tracks(song):
    """Return (kind, index, track) for regular, return and master tracks."""
    tracks = [("track", i, t) for i, t in enumerate(song.tracks)]
    tracks += [("return", i, t) for i, t in enumerate(song.return_tracks)]
    master = getattr(song, "master_track", None)
    if master is not None:
        tracks.append(("master", 0, master))
    return tracks


def walk_devices(devices, prefix):
    """Yield (path, device) for every device, recursing into rack chains."""
    for index, device in enumerate(devices):
        path = prefix + str(index)
        yield path, device
        if getattr(device, "can_have_chains", False) is not True:
            continue
        chain_groups = [("c", device.chains)]
        if hasattr(device, "return_chains"):
            chain_groups.append(("r", device.return_chains))
        for tag, chains in chain_groups:
            for chain_index, chain in enumerate(chains):
                sub = f"{path}.{tag}{chain_index}."
                yield from walk_devices(chain.devices, sub)


def _rack_matches(patterns, track_ref, path, rack, found):
    params = list(rack.parameters)
    for index, param in enumerate(params):
        name = getattr(param, "name", None)
        if not isinstance(name, str) or index + 1 >= len(params):
            continue
        target = params[index + 1]
        if getattr(target, "name", "") == "Chain Selector":
            continue
        for key, pattern in patterns.items():
            if pattern.match(name):
                found[key].append(
                    {
                        "track": dict(track_ref),
                        "device": {"name": str(rack.name), "path": path},
                        "rack": rack,
                        "trigger": param,
                        "target": target,
                        "macro_index": index,
                    }
                )


class SetIndex:
    """Registered macro-name patterns plus the matches found by the last rescan."""

    def __init__(self, song):
        self.song = song
        self.generation = 0
        self._patterns = {}
        self._matches = {}

    @property
    def patterns(self):
        return dict(self._patterns)

    def register(self, name, pattern):
        """Match rack macros whose name matches the compiled regex `pattern`."""
        self._patterns[name] = pattern
        self._matches.setdefault(name, [])

    def matches(self, name):
        """Matches for `name` from the last rescan."""
        return list(self._matches.get(name, []))

    def rescan(self):
        """Walk the set once and return {pattern name: [match, ...]} for every pattern."""
        found = {key: [] for key in self._patterns}
        if self.song is not None and self._patterns:
            for kind, index, track in all_tracks(self.song):
                track_ref = {"kind": kind, "index": index, "name": str(getattr(track, "name", "?"))}
                for path, device in walk_devices(track.devices, ""):
                    if getattr(device, "can_have_chains", False) is True:
                        _rack_matches(self._patterns, track_ref, path, device, found)
        self._matches = found
        self.generation += 1
        return {key: list(value) for key, value in found.items()}
