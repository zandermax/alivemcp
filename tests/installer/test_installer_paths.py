"""Tests for installer path discovery, symlink default and stale-copy warning."""

import os
from unittest.mock import patch

from installer import _mcp, _paths, _remote_script


def _write_script(folder, version):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "__init__.py"), "w", encoding="utf-8") as f:
        f.write(f'"""doc"""\n\n__version__ = "{version}"\n')


def test_read_script_version(tmp_path):
    _write_script(tmp_path / "s", "1.9.0")
    assert _paths.read_script_version(str(tmp_path / "s")) == "1.9.0"
    assert _paths.read_script_version(str(tmp_path / "missing")) is None


def test_find_uv_prefers_path_lookup(tmp_path):
    uv = tmp_path / "uv"
    uv.write_text("")
    with patch.object(_paths.shutil, "which", return_value=str(uv)):
        assert _paths.find_uv() == str(uv)


def test_find_uv_falls_back_to_known_locations(tmp_path):
    uv = tmp_path / "uv"
    uv.write_text("")
    uv.chmod(0o755)
    with patch.object(_paths.shutil, "which", return_value=None), patch.object(
        _paths, "_UV_CANDIDATES", [str(uv)]
    ):
        assert _paths.find_uv() == str(uv)


def test_find_uv_none(tmp_path):
    with patch.object(_paths.shutil, "which", return_value=None), patch.object(
        _paths, "_UV_CANDIDATES", [str(tmp_path / "nope")]
    ):
        assert _paths.find_uv() is None


def test_default_mode_is_symlink_except_windows():
    with patch.object(_remote_script, "SYSTEM", "Darwin"):
        assert _remote_script._default_mode() == "symlink"
    with patch.object(_remote_script, "SYSTEM", "Windows"):
        assert _remote_script._default_mode() == "copy"


def test_stale_copy_warns(tmp_path):
    repo, installed = tmp_path / "repo", tmp_path / "installed"
    _write_script(repo, "1.9.0")
    _write_script(installed, "1.7.0")
    with patch.object(_remote_script, "REMOTE_SCRIPT_SRC", str(repo)), patch.object(
        _remote_script, "warn"
    ) as warn:
        _remote_script._warn_if_stale_copy(str(installed))
    assert warn.call_count == 2
    assert "1.7.0" in warn.call_args_list[0][0][0]


def test_current_copy_and_symlink_do_not_warn(tmp_path):
    repo, installed = tmp_path / "repo", tmp_path / "installed"
    _write_script(repo, "1.9.0")
    _write_script(installed, "1.9.0")
    link = tmp_path / "link"
    link.symlink_to(repo)
    with patch.object(_remote_script, "REMOTE_SCRIPT_SRC", str(repo)), patch.object(
        _remote_script, "warn"
    ) as warn:
        _remote_script._warn_if_stale_copy(str(installed))
        _remote_script._warn_if_stale_copy(str(link))
    warn.assert_not_called()


def test_desktop_config_uses_absolute_uv(tmp_path):
    config = tmp_path / "claude_desktop_config.json"
    config.write_text('{"mcpServers": {"other": {"command": "x"}}}')
    answers = iter([str(config), "/srv/mcp_server.py", "/abs/bin/uv"])
    with patch.object(_mcp, "ask", side_effect=lambda *a, **k: next(answers)), patch.object(
        _mcp, "confirm", return_value=True
    ), patch.object(_mcp, "find_uv", return_value="/abs/bin/uv"):
        _mcp._mcp_claude_desktop()
    import json

    data = json.loads(config.read_text())
    assert data["mcpServers"]["alivemcp"]["command"] == "/abs/bin/uv"
    assert data["mcpServers"]["other"] == {"command": "x"}
