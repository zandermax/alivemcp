---
name: "health_check"
summary: ""
Live mapping: "No Live API calls; returns diagnostic info such as server version and uptime. Useful for monitoring."
---

# health_check

**Domain:** session

**Summary:** Performs a lightweight diagnostic check of the MCP service and returns version/uptime info.

**Parameters:** None

**Returns:** `ok`, `message`, `version` (script version), `tool_count`, `ableton_version` (major), `queue_size`, `python_version` (the Python bundled with Live, e.g. `3.11.6`).

**Live mapping:** Reads the application's major version only; everything else is script state. Useful for monitoring.
**Example request:**

```json
{ "action": "health_check" }
```

**Example response:**

```json
{ "ok": true, "message": "ALiveMCP Remote Script running (thread-safe)", "version": "1.10.0", "tool_count": 230, "ableton_version": "12", "queue_size": 0, "python_version": "3.11.6" }
```

**See also:**

- [ping](tools/session/ping.md)
