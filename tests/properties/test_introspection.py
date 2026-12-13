"""Tests for introspect_live_class (Live API member listing)."""

import sys
import types
from unittest.mock import MagicMock, patch

import pytest


def _fake_live():
    class Chain:
        """A rack chain."""

        name = property(lambda self: "x", lambda self, v: None, doc="Read/write chain name.")
        color = property(lambda self: 0, doc="Read-only colour.")
        MAX = 16

        def delete_device(self, index):
            """Delete a device."""

    chain_module = types.ModuleType("Chain")
    chain_module.Chain = Chain
    chain_module.helper = lambda: None
    live = types.ModuleType("Live")
    live.Chain = chain_module
    live.Application = MagicMock()
    app = live.Application.get_application.return_value
    app.get_major_version.return_value = 12
    app.get_minor_version.return_value = 4
    app.get_bugfix_version.return_value = 17
    return live


@pytest.fixture
def fake_live():
    live = _fake_live()
    with patch.dict(sys.modules, {"Live": live}):
        yield live


def test_lists_class_members_with_settable(tools, fake_live):
    result = tools.introspect_live_class("Chain.Chain")
    assert result["ok"] is True
    assert result["kind"] == "class"
    assert result["live_version"] == "12.4.17"
    by_name = {m["name"]: m for m in result["members"]}
    assert by_name["name"] == {
        "name": "name",
        "kind": "property",
        "settable": True,
        "doc": "Read/write chain name.",
    }
    assert by_name["color"]["settable"] is False
    assert by_name["delete_device"]["kind"] == "method"
    assert by_name["MAX"]["kind"] == "constant"
    assert by_name["MAX"]["value"] == "16"


def test_name_filter(tools, fake_live):
    result = tools.introspect_live_class("Chain.Chain", name_filter="NAM")
    assert [m["name"] for m in result["members"]] == ["name"]


def test_module_lists_only_classes(tools, fake_live):
    result = tools.introspect_live_class("Chain")
    assert result["kind"] == "module"
    assert [m["name"] for m in result["members"]] == ["Chain"]


def test_unknown_path(tools, fake_live):
    result = tools.introspect_live_class("Nope.Nope")
    assert result["ok"] is False
    assert "not found" in result["error"]


@pytest.mark.parametrize("bad", ["", "__class__", "Chain.__dict__", "a b", "os;rm", None])
def test_rejects_invalid_paths(tools, fake_live, bad):
    result = tools.introspect_live_class(bad)
    assert result["ok"] is False
