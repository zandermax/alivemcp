---
name: "load_device_from_browser"
summary: "Load a device from the Live browser onto a track by name."
Live mapping: "Live.Application.get_application().browser — searches audio_effects, instruments, midi_effects, drums, sounds, user_library, plugins; calls browser.load_item(item) on the selected track."
---

# load_device_from_browser

**Domain:** arrangement (browser)

**Summary:** Search the Live browser for a device by name and load it onto the target track.

**Parameters:**

- `track_index` (int) — 0-based track index
- `device_name` (string) — Case-insensitive device name. Exact match preferred; falls back to unique substring match. Returns an error listing near-matches if the name is ambiguous.
- `category` (string, optional) — Browser category to search first: `"audio_effects"`, `"instruments"`, `"midi_effects"`, `"drums"`, `"sounds"`, `"user_library"`, `"plugins"`. If omitted, all categories are searched. If the device is not found in the hinted category, the remaining categories are searched as a fallback.

**Live mapping:**

- Calls `Live.Application.get_application().browser` to access the browser tree.
- Sets `song.view.selected_track` to the target track (required — `load_item` targets the selected track).
- Calls `browser.load_item(item)` to load the device.
- Verifies insertion by checking that `len(track.devices)` increased.

**Example request:**

```json
{
  "action": "load_device_from_browser",
  "track_index": 1,
  "device_name": "Auto Filter",
  "category": "audio_effects"
}
```

**Example response (success):**

```json
{
  "ok": true,
  "device_index": 2,
  "device_name": "Auto Filter",
  "class_name": "AutoFilter"
}
```

**Example response (not found):**

```json
{ "ok": false, "error": "Device 'Flangeur' not found in browser" }
```

**Example response (ambiguous):**

```json
{ "ok": false, "error": "Ambiguous name 'Auto'. Matches: ['Auto Filter', 'Auto Pan']" }
```

**Notes:**

- `browser.load_item` is synchronous but if Live defers the action internally, the device count check will return an error. Retry once or use `get_track_devices` to confirm state.
- Plugin devices (VST/AU) live under the `"plugins"` category.

**See also:**

- [add_device](tools/devices/add_device.md)
- [get_track_devices](tools/devices/get_track_devices.md)
