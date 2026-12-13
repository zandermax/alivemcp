"""
Live API introspection: lists the members Live's Python API exposes on a class.

Read-only. Answers "is X writable / does Y exist in this Live version" against
the running Live instead of docs, e.g. introspect_live_class("Device.Device").
"""

import re
import types

_PATH_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*){0,3}$")
_DOC_MAX_CHARS = 200


def _first_doc_line(attr):
    """Return the first non-empty docstring line of attr, trimmed."""
    doc = getattr(attr, "__doc__", None) or ""
    for line in str(doc).splitlines():
        line = line.strip()
        if line:
            return line[:_DOC_MAX_CHARS]
    return ""


def _describe_member(name, attr):
    """Classify one class member as property, method, class or constant."""
    entry = {"name": name, "doc": _first_doc_line(attr)}
    if hasattr(attr, "fget"):
        entry["kind"] = "property"
        entry["settable"] = getattr(attr, "fset", None) is not None
    elif isinstance(attr, type):
        entry["kind"] = "class"
    elif callable(attr):
        entry["kind"] = "method"
    else:
        entry["kind"] = "constant"
        entry["value"] = repr(attr)[:_DOC_MAX_CHARS]
    return entry


def _live_version():
    """Return Live's version string, or None when unavailable."""
    try:
        import Live

        app = Live.Application.get_application()
        return f"{app.get_major_version()}.{app.get_minor_version()}.{app.get_bugfix_version()}"
    except Exception:
        return None


class AppIntrospectionMixin:
    def introspect_live_class(self, class_path, name_filter=""):
        """List the members Live's Python API exposes on a class or module

        See Also:
            Wiki: docs/wiki/tools/introspect_live_class.md

        Args:
            class_path: dotted path under the Live module, e.g. "Device.Device"
                (a class) or "Device" (a module, lists its classes).
            name_filter: optional case-insensitive substring to filter member names.

        Returns:
            {"ok", "class_path", "kind", "live_version", "count", "members"}; each member
            has name, kind (property/method/class/constant), doc, and settable for
            properties.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        try:
            if not isinstance(class_path, str) or not _PATH_RE.match(class_path):
                return {
                    "ok": False,
                    "error": "class_path must be dotted names under Live, e.g. 'Device.Device'",
                }
            import Live

            target = Live
            for part in class_path.split("."):
                if not hasattr(target, part):
                    return {"ok": False, "error": f"Live.{class_path} not found"}
                target = getattr(target, part)

            if isinstance(target, types.ModuleType):
                kind = "module"
            elif isinstance(target, type):
                kind = "class"
            else:
                return {"ok": False, "error": f"Live.{class_path} is not a class or module"}

            needle = (name_filter or "").lower()
            members = []
            for name in sorted(dir(target)):
                if name.startswith("_") or (needle and needle not in name.lower()):
                    continue
                attr = getattr(target, name, None)
                if kind == "module" and not isinstance(attr, type):
                    continue
                members.append(_describe_member(name, attr))

            return {
                "ok": True,
                "class_path": class_path,
                "kind": kind,
                "live_version": _live_version(),
                "count": len(members),
                "members": members,
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}
