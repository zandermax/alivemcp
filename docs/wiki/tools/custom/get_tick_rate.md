---
name: "get_tick_rate"
summary: "Measure how often Live calls the Remote Script's update_display() tick."
---

# get_tick_rate

Get Tick Rate

Report how often Live actually calls the Remote Script's `update_display()` tick, measured over the most recent ticks. This rate bounds how quickly queued MCP commands are processed and how smoothly script-driven parameter changes, such as Glide sweeps, can move.

Parameters: None

Returns:

- `ok`: boolean
- `ticks_per_second`: number
- `mean_interval_ms`, `min_interval_ms`, `max_interval_ms`: numbers
- `samples`: integer (ticks in the window, up to 200)
- `window_seconds`: number
- `seconds_since_last_tick`: number

Notes:

- Read-only. Returns an error until at least two ticks have been recorded after the script loads.
  **Example request:**

```json
{ "action": "get_tick_rate" }
```

**Example response:**

```json
{ "ok": true, "ticks_per_second": 10.0, "mean_interval_ms": 100.0, "min_interval_ms": 95.2, "max_interval_ms": 112.4, "samples": 200, "window_seconds": 19.9, "seconds_since_last_tick": 0.03 }
```
