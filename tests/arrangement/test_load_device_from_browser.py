"""
Tests for load_device_from_browser and add_device (real browser insertion).
"""

import sys
from unittest.mock import MagicMock

import pytest


def _make_browser_item(name, is_loadable=True, is_folder=False, children=None):
    item = MagicMock()
    item.name = name
    item.is_loadable = is_loadable
    item.is_folder = is_folder
    item.children = children or []
    return item


def _make_browser(items_by_category=None):
    browser = MagicMock()
    for cat in (
        "audio_effects",
        "instruments",
        "midi_effects",
        "drums",
        "sounds",
        "user_library",
        "plugins",
    ):
        getattr(browser, cat).children = []
    if items_by_category:
        for cat, items in items_by_category.items():
            getattr(browser, cat).children = items
    return browser


def _make_device(name, class_name="MockClass"):
    d = MagicMock()
    d.name = name
    d.class_name = class_name
    return d


@pytest.fixture
def live_module():
    return sys.modules["Live"]


@pytest.fixture(autouse=True)
def reset_live_browser(live_module):
    """Reset the shared Live MagicMock's browser after each test to prevent leakage."""
    yield
    live_module.Application.get_application.return_value.browser = MagicMock()
    live_module.Application.get_application.side_effect = None


def _attach_browser(live_module, browser):
    live_module.Application.get_application.return_value.browser = browser


def _setup_load_item(browser, track, new_device):
    """Make load_item append new_device to track.devices as a side effect."""

    def _side_effect(item):
        track.devices = list(track.devices) + [new_device]

    browser.load_item.side_effect = _side_effect


# ---------------------------------------------------------------------------
# load_device_from_browser
# ---------------------------------------------------------------------------


def test_exact_match_loads_device(tools, song, live_module):
    item = _make_browser_item("Auto Filter")
    browser = _make_browser({"audio_effects": [item]})
    _attach_browser(live_module, browser)
    track = song.tracks[0]
    new_device = _make_device("Auto Filter", "AutoFilter")
    _setup_load_item(browser, track, new_device)

    result = tools.load_device_from_browser(0, "Auto Filter")

    assert result["ok"] is True
    assert result["device_name"] == "Auto Filter"
    assert result["class_name"] == "AutoFilter"
    browser.load_item.assert_called_once_with(item)


def test_case_insensitive_exact_match(tools, song, live_module):
    item = _make_browser_item("Auto Filter")
    browser = _make_browser({"audio_effects": [item]})
    _attach_browser(live_module, browser)
    track = song.tracks[0]
    _setup_load_item(browser, track, _make_device("Auto Filter", "AutoFilter"))

    result = tools.load_device_from_browser(0, "auto filter")

    assert result["ok"] is True
    browser.load_item.assert_called_once_with(item)


def test_unique_substring_match(tools, song, live_module):
    item = _make_browser_item("Auto Filter")
    browser = _make_browser({"audio_effects": [item]})
    _attach_browser(live_module, browser)
    track = song.tracks[0]
    _setup_load_item(browser, track, _make_device("Auto Filter", "AutoFilter"))

    result = tools.load_device_from_browser(0, "Auto Fil")

    assert result["ok"] is True
    browser.load_item.assert_called_once_with(item)


def test_ambiguous_name_returns_error(tools, song, live_module):
    item1 = _make_browser_item("Auto Filter")
    item2 = _make_browser_item("Auto Pan")
    browser = _make_browser({"audio_effects": [item1, item2]})
    _attach_browser(live_module, browser)

    result = tools.load_device_from_browser(0, "Auto")

    assert result["ok"] is False
    assert "Ambiguous" in result["error"]
    assert "Auto Filter" in result["error"] or "Auto Pan" in result["error"]
    browser.load_item.assert_not_called()


def test_not_found_returns_error(tools, song, live_module):
    browser = _make_browser()
    _attach_browser(live_module, browser)

    result = tools.load_device_from_browser(0, "Nonexistent Device XYZ")

    assert result["ok"] is False
    assert "not found" in result["error"]
    browser.load_item.assert_not_called()


def test_invalid_track_index_negative(tools):
    result = tools.load_device_from_browser(-1, "Auto Filter")
    assert result["ok"] is False
    assert "Invalid track index" in result["error"]


def test_invalid_track_index_out_of_range(tools):
    result = tools.load_device_from_browser(999, "Auto Filter")
    assert result["ok"] is False
    assert "Invalid track index" in result["error"]


def test_load_item_no_device_added_returns_error(tools, song, live_module):
    item = _make_browser_item("Auto Filter")
    browser = _make_browser({"audio_effects": [item]})
    _attach_browser(live_module, browser)
    # load_item is a no-op — device count stays the same

    result = tools.load_device_from_browser(0, "Auto Filter")

    assert result["ok"] is False
    assert "no device was added" in result["error"]
    browser.load_item.assert_called_once_with(item)


def test_load_item_not_available(tools, song, live_module):
    browser = _make_browser({"audio_effects": [_make_browser_item("Auto Filter")]})
    del browser.load_item
    _attach_browser(live_module, browser)

    result = tools.load_device_from_browser(0, "Auto Filter")

    assert result["ok"] is False
    assert "not available" in result["error"]


def test_category_hint_searched_first(tools, song, live_module):
    inst_item = _make_browser_item("Operator")
    fx_item = _make_browser_item("Operator")
    browser = _make_browser({"instruments": [inst_item], "audio_effects": [fx_item]})
    _attach_browser(live_module, browser)
    track = song.tracks[0]
    _setup_load_item(browser, track, _make_device("Operator", "InstrumentVector"))

    result = tools.load_device_from_browser(0, "Operator", category="instruments")

    assert result["ok"] is True
    # Instruments searched first — exact match exits early
    browser.load_item.assert_called_once_with(inst_item)


def test_selected_track_set_before_load(tools, song, live_module):
    item = _make_browser_item("Reverb")
    browser = _make_browser({"audio_effects": [item]})
    _attach_browser(live_module, browser)
    track = song.tracks[0]
    _setup_load_item(browser, track, _make_device("Reverb"))

    tools.load_device_from_browser(0, "Reverb")

    assert song.view.selected_track == song.tracks[0]


def test_nested_folder_item_found(tools, song, live_module):
    child_item = _make_browser_item("Compressor")
    folder = _make_browser_item(
        "Dynamics", is_loadable=False, is_folder=True, children=[child_item]
    )
    browser = _make_browser({"audio_effects": [folder]})
    _attach_browser(live_module, browser)
    track = song.tracks[0]
    _setup_load_item(browser, track, _make_device("Compressor"))

    result = tools.load_device_from_browser(0, "Compressor")

    assert result["ok"] is True
    browser.load_item.assert_called_once_with(child_item)


def test_exception_propagated_as_error(tools, live_module):
    live_module.Application.get_application.side_effect = RuntimeError("Live crashed")

    result = tools.load_device_from_browser(0, "Auto Filter")

    assert result["ok"] is False
    assert "Live crashed" in result["error"]

    # Reset for other tests
    live_module.Application.get_application.side_effect = None


# ---------------------------------------------------------------------------
# add_device (delegation)
# ---------------------------------------------------------------------------


def test_add_device_delegates_to_load_device_from_browser(tools, song, live_module):
    item = _make_browser_item("EQ Eight")
    browser = _make_browser({"audio_effects": [item]})
    _attach_browser(live_module, browser)
    track = song.tracks[0]
    _setup_load_item(browser, track, _make_device("EQ Eight", "Eq8"))

    result = tools.add_device(0, "EQ Eight")

    assert result["ok"] is True
    assert result["device_name"] == "EQ Eight"
    browser.load_item.assert_called_once_with(item)


def test_add_device_invalid_track(tools):
    result = tools.add_device(99, "EQ Eight")
    assert result["ok"] is False
    assert "Invalid track index" in result["error"]


# ---------------------------------------------------------------------------
# add_master_device
# ---------------------------------------------------------------------------


def test_add_master_device_loads_onto_master(tools, song, live_module):
    item = _make_browser_item("Limiter")
    browser = _make_browser({"audio_effects": [item]})
    _attach_browser(live_module, browser)
    master = song.master_track
    master.devices = []
    _setup_load_item(browser, master, _make_device("Limiter", "Limiter"))

    result = tools.add_master_device("Limiter", category="audio_effects")

    assert result == {
        "ok": True,
        "device_index": 0,
        "device_name": "Limiter",
        "class_name": "Limiter",
    }
    assert song.view.selected_track is master
    browser.load_item.assert_called_once_with(item)


def test_add_master_device_not_found(tools, song, live_module):
    _attach_browser(live_module, _make_browser())
    song.master_track.devices = []

    result = tools.add_master_device("Flangeur")

    assert result == {"ok": False, "error": "Device 'Flangeur' not found in browser"}


def test_add_master_device_reports_no_insertion(tools, song, live_module):
    browser = _make_browser({"audio_effects": [_make_browser_item("Limiter")]})
    _attach_browser(live_module, browser)
    song.master_track.devices = []

    result = tools.add_master_device("Limiter")

    assert result == {"ok": False, "error": "load_item called but no device was added"}
