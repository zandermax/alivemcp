---
name: "add_device"
summary: "Add a device to a track by name via the Live browser."
Live mapping: "Delegates to load_device_from_browser(track_index, device_name)."
---

# add_device

**Domain:** devices

**Summary:** Add a named device to a track. Delegates to `load_device_from_browser` — searches the Live browser and calls `browser.load_item`.

**Parameters:**

- `track_index` (int) — 0-based track index
- `device_name` (string) — Case-insensitive device name (exact or unique substring match)

**Live mapping:**

- Delegates to `load_device_from_browser(track_index, device_name)`.
- For category-hinted search or plugin insertion, use `load_device_from_browser` directly with the `category` parameter.

**Example request:**

```json
{ "action": "add_device", "track_index": 1, "device_name": "Compressor" }
```

**Example response (success):**

```json
{
  "ok": true,
  "device_index": 0,
  "device_name": "Compressor",
  "class_name": "Compressor"
}
```

**Example response (not found):**

```json
{ "ok": false, "error": "Device 'Compressor' not found in browser" }
```

**See also:**

- [load_device_from_browser](tools/arrangement/load_device_from_browser.md)
- [get_track_devices](tools/devices/get_track_devices.md)
- [get_device_presets](tools/devices/get_device_presets.md)
