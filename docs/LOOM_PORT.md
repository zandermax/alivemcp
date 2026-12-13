# Features to port to loom

What this fork adds on top of the upstream tool set, recorded so loom can reimplement it. Each section states the contract, the Live behaviour it depends on, and where the current code lives.

Related: [GLIDE.md](GLIDE.md) (user setup), [wiki entry for introspect_live_class](wiki/tools/properties/introspect_live_class.md).

## Summary

| Feature | Status | Code |
| --- | --- | --- |
| Glide v1: tempo-synced macro sweeps | Shipped (script 1.8.0) | `ALiveMCP_Remote/glide/` |
| `introspect_live_class` tool | Shipped | `ALiveMCP_Remote/tools/properties/app_introspection.py` |
| MCP SDK pin (`mcp<2`) | Shipped, stopgap | `mcp_server.py`, `pyproject.toml` |
| Glide v2, labels, discoverability | Designed, not built | this file, [Glide v2 plan](#glide-v2-plan-not-built) |
| Annotation tools | Broken upstream; do not port | `tools/tracks/tracks_annotations.py`, `tools/clips/clips_extras.py` |

## Glide v1

Turns a toggled rack macro into a gradual, bar-synced sweep of another macro. Used live: a Maschine pad toggles the trigger, a low-pass filter fades over bars instead of cutting.

### Rack convention

- **Trigger:** a rack macro whose name starts with `Glide` (case-insensitive, word boundary). The user MIDI-maps a toggle pad to it.
- **Target:** the macro directly after the trigger in `RackDevice.parameters`. The user maps it to the parameter to sweep.
- **Range and direction:** set by the target macro's mapping Min/Max in Live, not by code. Min = rest (trigger off), Max = engaged (trigger on). Inverting Min/Max inverts the sweep.
- **Timing from the name:** `Glide` = down 2 bars, up 1 bar; `Glide 4` = 4/4; `Glide 2/0.5` = 2 down, 0.5 up.
- Racks are found at any nesting depth (chains and return chains), on tracks, return tracks and master.
- A target named `Chain Selector` is skipped.

### Runtime contract

- Runs from `update_display()` on Live's main thread, after queued commands; one `tick()` per call. Errors are logged, never raised into Live.
- **Rescan every 2 s:** walk the set, rebuild the pair list; per-pair state is kept by key `track name | device path | macro index`.
- **Poll, no listeners:** each tick reads the trigger value; on = value above the midpoint of its range. Avoids "Changes cannot be triggered by notifications" entirely.
- **On a trigger change:** start a ramp from the current position to 1 (on) or 0 (off).
- **Duration:** `bars × beats_per_bar × (4 / denominator) × 60 / tempo × |distance left|`. Read tempo and time signature at ramp start.
- **Progress is clock-based** (`time.time()`), not tick-counted, so tick jitter changes step count, never fade length.
- **Reversal:** toggling mid-ramp restarts from the current position with duration scaled by distance left.
- **Idle follow:** while no ramp runs, the stored position tracks the target's real value, so manual tweaks are respected.
- **Writes:** only when the value differs by more than 1e-6; skipped when `is_enabled` is false; clamped to `[min, max]`.
- **Dead objects:** any exception for a pair drops that pair and logs it; the next rescan re-finds it if it still exists.

### LOM members used

`Song.tracks`, `return_tracks`, `master_track`, `tempo`, `signature_numerator`, `signature_denominator`; `Track.devices`; `Device.can_have_chains`, `parameters`, `name`; `RackDevice.chains`, `return_chains`; `Chain.devices`; `DeviceParameter.name`, `value`, `min`, `max`, `is_enabled`.

### Known limits

- Live calls `update_display()` roughly every 100 ms, so a sweep moves in about 10 steps per second. Audibility not yet judged.
- Each write is likely its own undo step. Unverified.
- Relies on names: a typo in `Glide` means the pair is silently not found.

### Tests

`tests/glide/test_glide_engine.py`: name parsing, nested racks, timed up/down ramps, reversal, idle follow, dead-object drop. Uses plain fakes and an injectable clock; no Live needed.

## introspect_live_class

Lists the members Live's Python API exposes on a class or module, from the running Live. Used to settle "does X exist / is X writable in this version" first-hand.

- **Params:** `class_path` (dotted path under `Live`, e.g. `Chain.Chain`; a module such as `Device` lists its classes), `name_filter` (optional substring).
- **Returns:** `ok`, `class_path`, `kind` (`class`/`module`), `live_version` (`major.minor.bugfix`), `count`, `members[]` with `name`, `kind` (`property`/`method`/`class`/`constant`), `doc` (first docstring line), `settable` (properties), `value` (constants).
- **Settable** = the property object has a setter (`fset`). It does not prove a write succeeds.
- **Safety:** read-only; path must match `^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*){0,3}$`, so no dunder traversal; touches no Set objects.
- Tests: `tests/properties/test_introspection.py`.

## MCP SDK pin

- Unpinned `mcp>=1.0.0` resolved to a 2.x release that removed the low-level `Server.list_tools()` decorator; the server crashed on start.
- Pinned to `mcp>=1.0.0,<2` as a stopgap. loom's server should target the current SDK API rather than inherit the pin.

## Broken upstream: annotation tools

`get/set_track_annotation` and `get/set_clip_annotation` read `annotation` members that do not exist on Live 12.4.17 (confirmed by introspection). They always return "not available". Do not port.

## Facts established first-hand (Live 12.4.17)

Recorded in `lom-schema` as verification records on the Chain, Device, RackDevice and DeviceParameter access facts.

- Writable: `Chain.name`, `color`, `color_index`, `mute`, `solo`, `is_auto_colored`; `Device.name`; `RackDevice.is_showing_chains`, `selected_variation_index`; `DeviceParameter.value`, `display_value` (a float, not a label).
- Read-only: `DeviceParameter.name`, so macro names cannot be set by a script.
- Absent: any member for Info View text or annotations. Info text is reachable only through the `.als` / `.adg` file or Max for Live control annotations.
- Available calls relevant to Glide v2: `DeviceParameter.begin_gesture()` / `end_gesture()`, `RackDevice.insert_chain()`, `Chain.insert_device()`.
- `Application.show_message()` / `show_on_the_fly_message()` are modal dialogs; not usable during performance. The control surface's `show_message()` (status bar) is the non-blocking option.

## Glide v2 plan (not built)

### Rack layout

| Macro | Name | Role |
| --- | --- | --- |
| 1 | `Glide` | Trigger |
| 2 | any | Target |
| 3 | `Down` | Fade-in time (optional) |
| 4 | `Up` | Fade-out time (optional) |
| 5 | `Curve` | Fade shape (optional) |

- **Down / Up** snap to: instant, 1/4, 1/2, 1, 2, 3, 4, 6, 8, 12, 16 bars. Without the knobs, fall back to the name timing.
- **Curve:** centre = linear; one side slow start, other side fast start. Same shaping later for curved volume faders.
- **Bar-synced start:** the ramp waits for the next beat or bar (name flag such as `Glide bar`, or a sixth macro).
- **Undo:** wrap each ramp in `begin_gesture()` / `end_gesture()` on the target so a fade behaves like one user drag. Verify it yields one undo step.

### Labels

- **Label chain:** an empty, muted chain named `Glide…`, kept up to date as `Glide ↓4 ↑1`. The script can create it (`insert_chain`) and open the chain list (`is_showing_chains`).
- Rename only after knob movement stops (about 0.5 s) to limit undo entries and flicker.
- **Chain colour** shows state: idle, fading, engaged.
- **Status bar** readout while a config knob moves.
- Mute is required: an unmuted empty chain in an Audio Effect Rack passes a second copy of the dry signal.

### Discoverability

- **Feature registry:** each performance feature declares its name, macro names, defaults and control descriptions in one place; docs and tools read from it.
- **`get_glides` tool:** every Glide in the set with track, rack, timing, state and target mapping.
- **Status bar on Set load:** count and location of active Glides; warnings for broken pairs.
- **Template preset:** a "Glide Rack" `.adg` with pre-named macros and usage notes in its info text, written offline by the `.als` tooling.
- **Lint in the `.als` tooling:** flag Glide racks with an unmapped target or an inverted range.

### Fallbacks

- If stepping is audible and in-tick smoothing does not fix it: a JUCE "Glide Filter" plugin (sample-accurate, but only for its own filter).
- If label chains are unworkable on stage: a Max for Live device holding labelled controls only, read by the script by name.

## Setup notes

- Install the Remote Script as a symlink into `User Library/Remote Scripts` so edits apply on a Live restart.
- Control Surface slot: Input and Output set to None.
- Claude desktop runs MCP servers without the shell's `PATH`; use the absolute path to `uv` in its config.
