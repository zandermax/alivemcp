---
name: "add_master_device"
summary: "Load a device from the Live browser onto the master track by name."
---

# add_master_device

Add Master Device

Search the Live browser for a device by name and load it onto the master track, at the end of its chain. The master-track counterpart of `load_device_from_browser`, which only reaches regular tracks.

Parameters:

- `device_name` (string): Case-insensitive device name; exact match preferred, then unique substring
- `category` (string, optional): Browser category to search first: audio_effects, instruments, midi_effects, drums, sounds, user_library, plugins

Returns:

- `ok`: boolean
- `device_index`: integer (0-based position on the master track)
- `device_name`: string
- `class_name`: string

Notes:

- Selects the master track, because `browser.load_item` loads onto the selected track.
- Use the returned `device_index` with `get_master_device_params` and `set_master_device_param`.
  **Example request:**

```json
{ "action": "add_master_device", "device_name": "Limiter", "category": "audio_effects" }
```

**Example response:**

```json
{ "ok": true, "device_index": 0, "device_name": "Limiter", "class_name": "Limiter" }
```
