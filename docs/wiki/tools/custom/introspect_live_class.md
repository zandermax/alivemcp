---
name: "introspect_live_class"
summary: "List the members Live's Python API exposes on a class or module."
---

# introspect_live_class

Introspect Live Class

List the members Live's Python API exposes on a class or module, read from the running Live. Use it to check whether a member exists or is writable in this Live version before relying on it.

Parameters:

- `class_path` (string): dotted path under the `Live` module, e.g. `"Device.Device"`, `"Chain.Chain"`, or a module such as `"Device"` to list its classes
- `name_filter` (string, optional): case-insensitive substring to filter member names (default: "")

Returns:

- `ok`: boolean
- `class_path`: string
- `kind`: `"class"` or `"module"`
- `live_version`: string such as `"12.4.17"` (null if unavailable)
- `count`: integer
- `members`: list of `{name, kind, doc, settable?, value?}`; `kind` is `property`, `method`, `class` or `constant`; `settable` is set for properties

Notes:

- Read-only; touches no Live set objects.
- `settable: true` means the property has a setter in Live's API; Live can still reject a write at runtime (e.g. out of range).
  **Example request:**

```json
{ "action": "introspect_live_class", "class_path": "Chain.Chain", "name_filter": "name" }
```

**Example response:**

```json
{ "ok": true, "class_path": "Chain.Chain", "kind": "class", "live_version": "12.4.17", "count": 1, "members": [{ "name": "name", "kind": "property", "settable": true, "doc": "Read/write access to the chain's name." }] }
```
