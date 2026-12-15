"""
Glide scanner: finds Glide macro pairs in the Live set (read-only walk).

A Glide pair is a rack macro whose name starts with "Glide" (the trigger) plus
the macro directly after it (the target). Toggling the trigger, e.g. from a
MIDI-mapped pad, makes the GlideEngine sweep the target between its min and max.

Name format:  "Glide"        -> down 2 bars, up 1 bar
              "Glide 4"      -> down 4 bars, up 4 bars
              "Glide 2/0.5"  -> down 2 bars, up half a bar
"""

import re

from ..services.set_index import all_tracks, walk_devices

DEFAULT_DOWN_BARS = 2.0
DEFAULT_UP_BARS = 1.0

_NUM = r"(\d+(?:\.\d+)?)"
_GLIDE_NAME = re.compile(r"^\s*glide\b(?:\s+" + _NUM + r"(?:\s*/\s*" + _NUM + r")?)?", re.I)


class GlidePair:
    """One trigger/target macro pair, plus the timing parsed from its name."""

    __slots__ = (
        "key",
        "trigger",
        "target",
        "down_bars",
        "up_bars",
        "label",
        "track",
        "rack_name",
        "device_path",
    )

    def __init__(self, key, trigger, target, down_bars, up_bars, label, track, rack_name, path):
        self.key = key
        self.trigger = trigger
        self.target = target
        self.down_bars = down_bars
        self.up_bars = up_bars
        self.label = label
        self.track = track  # {"kind": "track"|"return"|"master", "index": int, "name": str}
        self.rack_name = rack_name
        self.device_path = path


def parse_glide_name(name):
    """Return (down_bars, up_bars) for a Glide trigger name, or None if it isn't one."""
    if not isinstance(name, str):
        return None
    match = _GLIDE_NAME.match(name)
    if not match:
        return None
    down, up = match.group(1), match.group(2)
    if down is None:
        return (DEFAULT_DOWN_BARS, DEFAULT_UP_BARS)
    down = float(down)
    return (down, float(up) if up is not None else down)


def _pairs_in_rack(track_ref, path, rack):
    params = list(rack.parameters)
    pairs = []
    for index, param in enumerate(params):
        bars = parse_glide_name(getattr(param, "name", None))
        if bars is None or index + 1 >= len(params):
            continue
        target = params[index + 1]
        if getattr(target, "name", "") == "Chain Selector":
            continue
        key = f"{track_ref['name']}|{path}|{index}"
        label = f"{track_ref['name']} > {rack.name} > {target.name}"
        pairs.append(
            GlidePair(key, param, target, bars[0], bars[1], label, track_ref, str(rack.name), path)
        )
    return pairs


def find_glide_pairs(song):
    """Walk every track's devices and return all Glide pairs found."""
    pairs = []
    for kind, index, track in all_tracks(song):
        track_ref = {"kind": kind, "index": index, "name": str(getattr(track, "name", "?"))}
        for path, device in walk_devices(track.devices, ""):
            if getattr(device, "can_have_chains", False) is True:
                pairs.extend(_pairs_in_rack(track_ref, path, device))
    return pairs
