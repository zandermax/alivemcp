---
name: "list_behaviors"
summary: "List the custom behaviors this script provides, with setup steps and active counts."
---

# list_behaviors

List Behaviors

List every custom behavior the Remote Script provides: what it does, how to set it up in a Set, which controls it uses, and how many instances are active right now. Custom behaviors run inside Live on their own; a Set enables them through naming conventions (for example a rack macro named `Glide`).

Parameters: None

Returns:

- `ok`: boolean
- `count`: integer
- `behaviors`: list of `{name, summary, setup, controls, active_count}`; `setup` is a list of steps, `controls` a list of `{macro, role}`

Notes:

- Read-only.
- See also [get_active_behaviors](get_active_behaviors.md) for where each behavior is active.
  **Example request:**

```json
{ "action": "list_behaviors" }
```

**Example response:**

```json
{ "ok": true, "count": 1, "behaviors": [{ "name": "glide", "summary": "Toggling a rack macro named Glide sweeps the next macro over a number of bars.", "setup": ["..."], "controls": [{ "macro": "Glide…", "role": "trigger" }], "active_count": 1 }] }
```
