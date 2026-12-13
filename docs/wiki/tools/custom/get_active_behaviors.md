---
name: "get_active_behaviors"
summary: "List the custom behaviors active in the Set, for one track or grouped for the whole song."
---

# get_active_behaviors

Get Active Behaviors

List every active custom behavior instance in the Set, either on one regular track or for the whole song grouped by track (regular, return and master). Rescans the Set first, so the answer reflects its current state.

Parameters:

- `track_index` (integer, optional): 0-based regular track index; omit for the whole song

Returns:

- `ok`: boolean
- `scope`: `"track"` or `"song"`
- `count`: integer
- `behaviors` (track scope): list of behavior records
- `tracks` (song scope): list of `{track, behaviors}`
- Each behavior record: `behavior`, `track` (`{kind, index, name}`; `kind` is `track`, `return` or `master`), `device` (`{name, path}`), `trigger`, `target`, `settings`, `state`, `position` (0.0 at rest, 1.0 engaged)

Notes:

- Glide states: `rest`, `engaging`, `engaged`, `releasing`. Glide settings: `on_bars`, `off_bars`.
- Read-only. See also [list_behaviors](list_behaviors.md).
  **Example request:**

```json
{ "action": "get_active_behaviors", "track_index": 1 }
```

**Example response:**

```json
{ "ok": true, "scope": "track", "track_index": 1, "count": 1, "behaviors": [{ "behavior": "glide", "track": { "kind": "track", "index": 1, "name": "Top Drums" }, "device": { "name": "Audio Effect Rack", "path": "2" }, "trigger": "Glide", "target": "4 Frequency A", "settings": { "on_bars": 2.0, "off_bars": 1.0 }, "state": "rest", "position": 0.0 }] }
```
