"""Path discovery for the installer: the uv executable and installed Remote Script versions."""

import os
import re
import shutil

_UV_CANDIDATES = [
    "~/.local/bin/uv",
    "~/.cargo/bin/uv",
    "~/.homebrew/bin/uv",
    "/opt/homebrew/bin/uv",
    "/usr/local/bin/uv",
]

_VERSION_RE = re.compile(r'^__version__\s*=\s*["\']([^"\']+)["\']', re.M)


def find_uv():
    """Absolute path to uv, or None.

    Desktop apps (Claude Desktop) start MCP servers without the shell's PATH, so the config
    must name uv by absolute path rather than relying on PATH lookup.
    """
    found = shutil.which("uv")
    if found:
        return os.path.abspath(found)
    for candidate in _UV_CANDIDATES:
        path = os.path.expanduser(candidate)
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def read_script_version(script_dir):
    """The __version__ declared in a Remote Script folder's __init__.py, or None."""
    try:
        with open(os.path.join(script_dir, "__init__.py"), encoding="utf-8") as f:
            match = _VERSION_RE.search(f.read())
        return match.group(1) if match else None
    except OSError:
        return None
