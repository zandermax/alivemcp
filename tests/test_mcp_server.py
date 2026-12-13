"""Tests for mcp_server.py and ableton_client.py.

_call_ableton transport tests target ableton_client directly.
MCP tool-wiring tests (list_tools / call_tool) use mcp_server.

The mcp module is an external dependency not available in the test environment,
so we stub it before importing mcp_server.
"""

import asyncio
import json
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock, patch

# ---------------------------------------------------------------------------
# Stub the `mcp` package before importing mcp_server
# ---------------------------------------------------------------------------


def _make_mcp_stub():
    """Minimal stand-in for the mcp 2.x API surface mcp_server uses."""
    mcp = ModuleType("mcp")
    mcp.server = ModuleType("mcp.server")
    mcp.server.lowlevel = ModuleType("mcp.server.lowlevel")
    mcp.server.stdio = ModuleType("mcp.server.stdio")
    mcp.types = ModuleType("mcp.types")

    class _Model:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class _Server:
        def __init__(self, name, **kwargs):
            self.name = name
            self.kwargs = kwargs

    mcp.types.Tool = type("Tool", (_Model,), {})
    mcp.types.TextContent = type("TextContent", (_Model,), {})
    mcp.types.ListToolsResult = type("ListToolsResult", (_Model,), {})
    mcp.types.CallToolResult = type("CallToolResult", (_Model,), {})
    mcp.server.lowlevel.Server = _Server
    mcp.server.stdio.stdio_server = MagicMock()
    return mcp


try:  # use the real SDK when it is installed; otherwise the stub
    import mcp.server.lowlevel  # noqa: F401
    import mcp.server.stdio  # noqa: F401
    import mcp.types  # noqa: F401
except ImportError:
    _mcp_stub = _make_mcp_stub()
    for _name, _module in {
        "mcp": _mcp_stub,
        "mcp.server": _mcp_stub.server,
        "mcp.server.lowlevel": _mcp_stub.server.lowlevel,
        "mcp.server.stdio": _mcp_stub.server.stdio,
        "mcp.types": _mcp_stub.types,
    }.items():
        sys.modules[_name] = _module

import ableton_client  # noqa: E402
import mcp_server  # noqa: E402 (import after stub setup)

# ---------------------------------------------------------------------------
# _call_ableton
# ---------------------------------------------------------------------------


def _fake_socket_response(response_dict):
    """Return a context-manager mock socket that yields the given JSON response."""
    raw = (json.dumps(response_dict) + "\n").encode()
    sock = MagicMock()
    sock.recv.side_effect = [raw, b""]  # one chunk then EOF
    ctx = MagicMock()
    ctx.__enter__ = MagicMock(return_value=sock)
    ctx.__exit__ = MagicMock(return_value=False)
    return ctx


def test_call_ableton_success():
    expected = {"ok": True, "bpm": 128.0}
    with patch(
        "ableton_client.socket.create_connection", return_value=_fake_socket_response(expected)
    ):
        result = ableton_client._call_ableton("set_tempo", {"bpm": 128})
    assert result["ok"] is True
    assert result["bpm"] == 128.0


def test_call_ableton_sends_action_in_payload():
    expected = {"ok": True}
    captured = {}

    def fake_create_connection(addr, timeout):
        ctx = _fake_socket_response(expected)
        inner_sock = ctx.__enter__.return_value

        def capture_send(data):
            captured["sent"] = json.loads(data.decode().strip())

        inner_sock.sendall.side_effect = capture_send
        return ctx

    with patch("ableton_client.socket.create_connection", side_effect=fake_create_connection):
        ableton_client._call_ableton("set_tempo", {"bpm": 140})

    assert captured["sent"]["action"] == "set_tempo"
    assert captured["sent"]["bpm"] == 140


def test_call_ableton_connection_refused():
    with patch("ableton_client.socket.create_connection", side_effect=ConnectionRefusedError):
        result = ableton_client._call_ableton("ping", {})
    assert result["ok"] is False
    assert "Cannot connect" in result["error"]
    assert "9004" in result["error"]


def test_call_ableton_generic_exception():
    with patch("ableton_client.socket.create_connection", side_effect=OSError("network failure")):
        result = ableton_client._call_ableton("ping", {})
    assert result["ok"] is False
    assert "network failure" in result["error"]


def test_call_ableton_malformed_json_response():
    sock = MagicMock()
    sock.recv.side_effect = [b"not-valid-json\n", b""]
    ctx = MagicMock()
    ctx.__enter__ = MagicMock(return_value=sock)
    ctx.__exit__ = MagicMock(return_value=False)
    with patch("ableton_client.socket.create_connection", return_value=ctx):
        result = ableton_client._call_ableton("ping", {})
    assert result["ok"] is False


# ---------------------------------------------------------------------------
# list_tools
# ---------------------------------------------------------------------------


def _params(name, arguments):
    return SimpleNamespace(name=name, arguments=arguments)


def test_list_tools_count_matches_tool_defs():
    """Every entry in TOOL_DEFS appears in the list returned by list_tools."""
    result = asyncio.run(mcp_server.handle_list_tools(None, None))
    assert len(result.tools) == len(mcp_server.TOOL_DEFS)


def test_list_tools_names_and_schemas_match_tool_defs():
    result = asyncio.run(mcp_server.handle_list_tools(None, None))
    by_name = {t.name: t for t in result.tools}
    assert set(by_name) == {name for name, _, _ in mcp_server.TOOL_DEFS}
    name, desc, schema = mcp_server.TOOL_DEFS[0]
    assert by_name[name].description == desc
    assert by_name[name].input_schema == schema


def test_server_registers_handlers():
    server = mcp_server.server
    handlers = getattr(server, "kwargs", None)
    if handlers is not None:  # stub records constructor kwargs
        assert handlers["on_list_tools"] is mcp_server.handle_list_tools
        assert handlers["on_call_tool"] is mcp_server.handle_call_tool


# ---------------------------------------------------------------------------
# call_tool
# ---------------------------------------------------------------------------


def test_call_tool_dispatches_correct_payload():
    expected = {"ok": True, "message": "pong"}
    with patch.object(mcp_server, "_call_ableton", return_value=expected) as mock_ca:
        result = asyncio.run(mcp_server.handle_call_tool(None, _params("ping", {})))
    mock_ca.assert_called_once_with("ping", {})
    assert len(result.content) == 1
    assert json.loads(result.content[0].text)["ok"] is True
    assert result.is_error is False


def test_call_tool_missing_arguments_become_empty_dict():
    with patch.object(mcp_server, "_call_ableton", return_value={"ok": True}) as mock_ca:
        asyncio.run(mcp_server.handle_call_tool(None, _params("ping", None)))
    mock_ca.assert_called_once_with("ping", {})


def test_call_tool_flags_error_response():
    error_resp = {"ok": False, "error": "Ableton offline"}
    with patch.object(mcp_server, "_call_ableton", return_value=error_resp):
        result = asyncio.run(mcp_server.handle_call_tool(None, _params("ping", {})))
    parsed = json.loads(result.content[0].text)
    assert parsed["ok"] is False
    assert "Ableton offline" in parsed["error"]
    assert result.is_error is True
