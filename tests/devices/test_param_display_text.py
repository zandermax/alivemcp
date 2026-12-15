"""Parameter tools return Live's formatted text and survive non-quantized value_items.

Uses the FakeDeviceParameter from conftest, whose display_value is a float and
whose value_items raises when the parameter is not quantized, as in Live 12.
"""

from unittest.mock import MagicMock

import pytest

EXPECTED = [
    {"name": "Release", "display_value": "10.6 s", "raw_value": 10558.0, "value_items": []},
    {"name": "Mode", "display_value": "On", "raw_value": 1.0, "value_items": ["Off", "On"]},
]


def _device(params, class_name="Drift"):
    device = MagicMock()
    device.name = class_name
    device.class_name = class_name
    device.is_active = True
    device.parameters = params
    return device


@pytest.fixture
def wired(song, live_params):
    song.tracks[0].devices = [_device(live_params)]
    song.master_track.devices = [_device(live_params)]
    rack = _device([], class_name="AudioEffectGroupDevice")
    chain = MagicMock()
    chain.devices = [_device(live_params)]
    rack.chains = [chain]
    song.tracks[0].devices.append(rack)
    return song


def _assert_params(params):
    assert [
        {k: p[k] for k in ("name", "display_value", "raw_value", "value_items")} for p in params
    ] == EXPECTED


@pytest.mark.parametrize(
    "call, extract",
    [
        (lambda t: t.get_all_param_display_values(0, 0), lambda r: r["parameters"]),
        (lambda t: t.get_track_device_params(0, 0), lambda r: r["parameters"]),
        (lambda t: t.get_track_chain_summary(0), lambda r: r["devices"][0]["parameters"]),
        (lambda t: t.get_master_device_params(0), lambda r: r["parameters"]),
        (lambda t: t.get_master_chain_summary(), lambda r: r["devices"][0]["parameters"]),
        (
            lambda t: t.get_rack_contents(0, 1),
            lambda r: r["chains"][0]["devices"][0]["parameters"],
        ),
    ],
)
def test_param_listing_tools_return_live_text(tools, wired, call, extract):
    result = call(tools)
    assert result["ok"] is True, result
    _assert_params(extract(result))


def test_get_device_param_display_value_returns_live_text(tools, wired):
    result = tools.get_device_param_display_value(0, 0, 0)
    assert result == {
        "ok": True,
        "display_value": "10.6 s",
        "raw_value": 10558.0,
        "name": "Release",
    }


def test_get_master_device_param_info_returns_live_text(tools, wired):
    result = tools.get_master_device_param_info(0, "Release")
    assert result["ok"] is True, result
    assert (result["display_value"], result["value_items"]) == ("10.6 s", [])


@pytest.mark.parametrize(
    "call",
    [
        lambda t, n, v: t.set_device_parameter_by_name(0, 0, n, v),
        lambda t, n, v: t.set_track_device_param_by_name(0, 0, n, v),
        lambda t, n, v: t.set_master_device_param_by_name(0, n, v),
    ],
)
def test_set_by_name_returns_live_text(tools, wired, call):
    assert call(tools, "Release", 10558.0)["display_value"] == "10.6 s"
    assert call(tools, "Mode", "Off")["display_value"] == "Off"
    result = call(tools, "Release", "fast")
    assert result == {"ok": False, "error": "Parameter has no value_items for string lookup"}


def test_unitless_display_text_is_stripped(tools, song, live_params):
    """Live formats unitless values with a trailing space ("0.00 ")."""
    live_params[0]._text = "0.00 "
    song.tracks[0].devices = [_device(live_params)]
    result = tools.get_device_param_display_value(0, 0, 0)
    assert result["display_value"] == "0.00"
