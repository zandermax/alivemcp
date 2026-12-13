"""
Custom behavior tools: what behaviors exist and which are active, per track or for the whole song.

Reads the BehaviorHost that ALiveMCP attaches as self._behavior_host.
"""

_NO_HOST = {"ok": False, "error": "Custom behaviors are not running in this script instance"}


def _track_key(track):
    return (track["kind"], track["index"])


class BehaviorsToolsMixin:
    def list_behaviors(self):
        """List every custom behavior this script provides, with setup steps and active counts

        See Also:
            Wiki: docs/wiki/tools/list_behaviors.md

        Args:
            None.

        Returns:
            {"ok", "count", "behaviors"}; each behavior has name, summary, setup, controls and
            active_count.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        host = getattr(self, "_behavior_host", None)
        if host is None:
            return dict(_NO_HOST)
        try:
            behaviors = host.describe()
            return {"ok": True, "count": len(behaviors), "behaviors": behaviors}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def get_active_behaviors(self, track_index=None):
        """List the custom behaviors active in the Set, for one track or grouped for the whole song

        See Also:
            Wiki: docs/wiki/tools/get_active_behaviors.md

        Args:
            track_index: optional 0-based regular track index; omit for the whole song.

        Returns:
            Track scope: {"ok", "scope": "track", "track_index", "count", "behaviors"}.
            Song scope: {"ok", "scope": "song", "count", "tracks"}; each entry of tracks has
            track and behaviors. Each behavior record has behavior, track, device, trigger,
            target, settings, state and position.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        host = getattr(self, "_behavior_host", None)
        if host is None:
            return dict(_NO_HOST)
        try:
            records = host.active()
            if track_index is not None:
                index = int(track_index)
                selected = [
                    r
                    for r in records
                    if r["track"]["kind"] == "track" and r["track"]["index"] == index
                ]
                return {
                    "ok": True,
                    "scope": "track",
                    "track_index": index,
                    "count": len(selected),
                    "behaviors": selected,
                }
            groups = {}
            order = []
            for record in records:
                key = _track_key(record["track"])
                if key not in groups:
                    groups[key] = {"track": dict(record["track"]), "behaviors": []}
                    order.append(key)
                groups[key]["behaviors"].append(record)
            return {
                "ok": True,
                "scope": "song",
                "count": len(records),
                "tracks": [groups[k] for k in order],
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}
