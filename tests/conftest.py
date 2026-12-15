"""
Pytest configuration and shared fixtures.

The `Live` module is only available inside the Ableton runtime, so we stub it
out here before any project code is imported. All test files inherit this
automatically — no explicit import needed.
"""

import sys
from unittest.mock import MagicMock

import pytest

sys.modules["Live"] = MagicMock()


@pytest.fixture
def song():
    """A fully-wired mock song with one track, one scene, and one return track."""
    clip_slot = MagicMock()
    clip_slot.has_clip = True

    device = MagicMock()

    arrangement_clip = MagicMock()

    track = MagicMock()
    track.clip_slots = [clip_slot]
    track.devices = [device]
    track.arrangement_clips = [arrangement_clip]

    cue_point = MagicMock()

    s = MagicMock()
    s.tracks = [track]
    s.scenes = [MagicMock()]
    s.return_tracks = [MagicMock()]
    s.cue_points = [cue_point]
    return s


class FakeDeviceParameter:
    """DeviceParameter double matching Live 12 where MagicMock would hide bugs.

    display_value is a float (not the GUI text), str_for_value gives the text,
    and value_items raises on non-quantized parameters as Live does.
    """

    def __init__(self, name, value, min_, max_, text, is_quantized=False, items=()):
        self.name = name
        self.value = value
        self.min = min_
        self.max = max_
        self.is_quantized = is_quantized
        self._text = text
        self._items = list(items)

    @property
    def display_value(self):
        return float(self.value)

    @property
    def value_items(self):
        if not self.is_quantized:
            raise RuntimeError("Only quantized parameters have value items")
        return self._items

    def str_for_value(self, value):
        if self.is_quantized:
            return self._items[int(value)]
        return self._text


@pytest.fixture
def live_params():
    """A continuous (Release, 10.6 s) and a quantized (Mode) FakeDeviceParameter."""
    return [
        FakeDeviceParameter("Release", 10558.0, 1.0, 60000.0, "10.6 s"),
        FakeDeviceParameter("Mode", 1.0, 0.0, 1.0, "", is_quantized=True, items=["Off", "On"]),
    ]


@pytest.fixture
def c_instance():
    """A mock Ableton ControlSurface instance."""
    return MagicMock()


@pytest.fixture
def tools(song, c_instance):
    """A fully-constructed LiveAPITools instance backed by mock objects."""
    from ALiveMCP_Remote.liveapi_tools import LiveAPITools

    return LiveAPITools(song, c_instance)
