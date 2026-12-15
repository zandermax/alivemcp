# Features to port to loom

What this fork adds on top of the upstream tool set, recorded so loom can reimplement it. Each section states the contract, the Live behaviour it depends on, and where the current code lives.

Related: [BEHAVIORS.md](BEHAVIORS.md) (writing behaviors), [GLIDE.md](GLIDE.md) (user setup), wiki pages under [wiki/tools/custom](wiki/tools/custom/).

## Categories

- **Custom behaviors:** features that run inside Live on their own, enabled by how a Set is built (naming conventions on racks and macros). They need no MCP client while they run. Code: `ALiveMCP_Remote/behaviors/`.
- **Custom tools:** MCP tools this fork adds. Registered under "Custom tools" in `registry.py`; wiki pages in `docs/wiki/tools/custom/`. Code: `ALiveMCP_Remote/tools/behaviors/`, `ALiveMCP_Remote/tools/properties/app_introspection.py`.

## Summary

| Item | Category | Status |
| --- | --- | --- |
| Behavior host and registry | Custom behaviors | Shipped (script 1.9.0) |
| Glide v1: tempo-synced macro sweeps | Custom behaviors | Shipped (script 1.8.0) |
| `list_behaviors`, `get_active_behaviors` | Custom tools | Shipped (script 1.9.0) |
| `introspect_live_class` | Custom tools | Shipped (script 1.8.0) |
| `get_tick_rate` | Custom tools | Shipped (script 1.10.0) |
| `add_master_device` | Custom tools | Shipped (script 1.10.3) |
| `get_rack_contents` filters, `health_check.python_version` | Upstream tool changes | Shipped (script 1.10.0) |
| MCP server on the mcp 2.x API | Infrastructure | Shipped |
| Installer: symlink default, absolute `uv` path | Infrastructure | Shipped |
| Tool-definition sync from the wiki | Infrastructure | Shipped |
| Glide v2, labels | Custom behaviors | Designed, not built ([plan](#glide-v2-plan-not-built)) |
| Annotation tools | Upstream | Removed (script 1.10.0); do not port |

## Custom behaviors

How to write one, the behavior contract, and the runtime facts they depend on (tick rate, undo, writable members): [BEHAVIORS.md](BEHAVIORS.md). The host (`behaviors/host.py`) and registry (`behaviors/registry.py`) are part of the port.

### Glide v1

Turns a toggled rack macro into a gradual, bar-synced sweep of another macro. Used live: a Maschine pad toggles the trigger, a low-pass filter fades over bars instead of cutting.

#### Rack convention

- **Trigger:** a rack macro whose name starts with `Glide` (case-insensitive, word boundary). The user MIDI-maps a toggle pad to it.
- **Target:** the macro directly after the trigger in `RackDevice.parameters`. The user maps it to the parameter to sweep.
- **Range and direction:** set by the target macro's mapping Min/Max in Live, not by code. Min = rest (trigger off), Max = engaged (trigger on). Inverting Min/Max inverts the sweep.
- **Timing from the name:** `Glide` = down 2 bars, up 1 bar; `Glide 4` = 4/4; `Glide 2/0.5` = 2 down, 0.5 up.
- Racks are found at any nesting depth (chains and return chains), on tracks, return tracks and master.
- A target named `Chain Selector` is skipped.

#### Runtime contract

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

#### LOM members used

`Song.tracks`, `return_tracks`, `master_track`, `tempo`, `signature_numerator`, `signature_denominator`; `Track.devices`; `Device.can_have_chains`, `parameters`, `name`; `RackDevice.chains`, `return_chains`; `Chain.devices`; `DeviceParameter.name`, `value`, `min`, `max`, `is_enabled`.

#### Observed behaviour (Live 12.4.17, by ear and by undo history)

- **Smoothness:** no audible difference from a drawn automation fade at 8, 1 and 0.25 bars on an EQ Eight low-pass sweep. Steps between ticks are not heard.
- **Undo:** one full fade leaves 2 undo steps: the target value, then the trigger macro. Live groups the script's per-tick writes; no gesture wrapping is needed.
- **Reversal** mid-fade turns around without a jump.

#### Known limits

- Sweep resolution is one write per `update_display()` tick: about 10 per second, measured with `get_tick_rate`.
- Relies on names: a typo in `Glide` means the pair is silently not found.

#### Reported state

- `state`: `rest` (off, idle), `engaging` (ramping on), `engaged` (on, idle), `releasing` (ramping off).
- `settings`: `on_bars`, `off_bars`. `position`: 0.0 at rest to 1.0 engaged.

#### Tests

`tests/behaviors/test_glide_engine.py`: name parsing, nested racks, return and master tracks, timed ramps, reversal, idle follow, dead-object drop, reported state. Plain fakes and an injectable clock; no Live needed.

## Custom tools

### list_behaviors

- **Params:** none.
- **Returns:** `ok`, `count`, `behaviors[]` with `name`, `summary`, `setup`, `controls`, `active_count`.

### get_active_behaviors

- **Params:** `track_index` (optional, regular tracks only).
- **Track scope:** `ok`, `scope: "track"`, `track_index`, `count`, `behaviors[]`.
- **Song scope:** `ok`, `scope: "song"`, `count`, `tracks[]` of `{track, behaviors}`, covering regular, return and master tracks in Set order.
- Tests: `tests/behaviors/test_behavior_host_and_tools.py`.

### get_tick_rate

- **Params:** none.
- **Returns:** `ok`, `ticks_per_second`, `mean_interval_ms`, `min_interval_ms`, `max_interval_ms`, `samples` (up to 200), `window_seconds`, `seconds_since_last_tick`.
- A `TickMeter` (`tick_meter.py`) records a timestamp at the start of every `update_display()`.
- Tests: `tests/test_tick_meter.py`.

### introspect_live_class

Lists the members Live's Python API exposes on a class or module, from the running Live. Used to settle "does X exist / is X writable in this version" first-hand.

- **Params:** `class_path` (dotted path under `Live`, e.g. `Chain.Chain`; a module such as `Device` lists its classes), `name_filter` (optional substring).
- **Returns:** `ok`, `class_path`, `kind` (`class`/`module`), `live_version` (`major.minor.bugfix`), `count`, `members[]` with `name`, `kind` (`property`/`method`/`class`/`constant`), `doc` (first docstring line), `settable` (properties), `value` (constants).
- **Settable** = the property object has a setter (`fset`). It does not prove a write succeeds.
- **Safety:** read-only; path must match `^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*){0,3}$`, so no dunder traversal; touches no Set objects.
- Tests: `tests/properties/test_introspection.py`.

### add_master_device

- **Params:** `device_name`, `category` (optional), as for `load_device_from_browser`.
- **Returns:** `ok`, `device_index`, `device_name`, `class_name`.
- Upstream `load_device_from_browser` / `add_device` take only a regular `track_index`, so nothing could put a device on the master track. The browser-loading body is shared through `_load_browser_device_onto(track, ...)`; this tool passes `song.master_track`.
- Tests: `tests/arrangement/test_load_device_from_browser.py`.

## Infrastructure

### MCP server on mcp 2.x

- mcp 2.x removed the low-level `Server.list_tools()` / `call_tool()` decorators; an unpinned `mcp>=1` crashed the server on start.
- The server now passes `on_list_tools` / `on_call_tool` handlers to `Server(...)` and requires `mcp>=2,<3`.
- Tool calls whose Remote Script response has `ok: false` return an MCP result with `is_error: true`.

### Installer

- The Remote Script is symlinked by default (copy on Windows); an existing copy with a different `__version__` triggers a warning.
- MCP client configs get the absolute path to `uv`; desktop apps start servers without the shell's `PATH`.

### Tool-definition sync

- `scripts/generate_from_wiki.py --check` fails when `mcp_tool_defs/` and the registry differ; `--apply` adds a definition generated from the wiki page for each missing tool and drops definitions for removed tools.
- Existing definitions are never rewritten.

## Changes to upstream tools

- `get_rack_contents`: optional `param_filter` (substring) and `include_params` (false returns `param_count` only). A full EQ Eight is about 100 parameters.
- `health_check`: adds `python_version`, the Python bundled with Live.

## Removed upstream: annotation tools

`get/set_track_annotation` and `get/set_clip_annotation` read `annotation` members that do not exist on Live 12.4.17 (confirmed by introspection), so they always failed. Removed in script 1.10.0. Do not port.

## Facts established first-hand (Live 12.4.17)

Recorded in `lom-schema` as verification records on the Chain, Device, RackDevice and DeviceParameter access facts.

- Writable: `Chain.name`, `color`, `color_index`, `mute`, `solo`, `is_auto_colored`; `Device.name`; `RackDevice.is_showing_chains`, `selected_variation_index`; `DeviceParameter.value`, `display_value` (a float, not a label).
- Read-only: `DeviceParameter.name`, so macro names cannot be set by a script.
- `DeviceParameter.display_value` is not the text Live shows; `str_for_value(value)` returns it (e.g. `10.6 s`). Parameter tools use it since script 1.10.2, with surrounding whitespace stripped since 1.10.3 (unitless values come back as `"0.50 "`).
- `DeviceParameter.value_items` raises "Only quantized parameters have value items" when `is_quantized` is false; read it only for quantized parameters.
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

- New controls extend Glide's `CONTROLS` and `settings` so the custom tools report them.
- **Down / Up** snap to: instant, 1/4, 1/2, 1, 2, 3, 4, 6, 8, 12, 16 bars. Without the knobs, fall back to the name timing.
- **Curve:** centre = linear; one side slow start, other side fast start. Same shaping later for curved volume faders.
- **Bar-synced start:** the ramp waits for the next beat or bar (name flag such as `Glide bar`, or a sixth macro).

### Labels

- **Label chain:** an empty, muted chain named `Glide…`, kept up to date as `Glide ↓4 ↑1`. The script can create it (`insert_chain`) and open the chain list (`is_showing_chains`).
- Rename only after knob movement stops (about 0.5 s) to limit undo entries and flicker.
- **Chain colour** shows state: idle, fading, engaged.
- **Status bar** readout while a config knob moves.
- Mute is required: an unmuted empty chain in an Audio Effect Rack passes a second copy of the dry signal.

### Discoverability

- Done: the behavior registry and self-description, `list_behaviors`, `get_active_behaviors`.
- **Status bar on Set load:** count and location of active behaviors; warnings for broken pairs.
- **Template preset:** a "Glide Rack" `.adg` with pre-named macros and usage notes in its info text, written offline by the `.als` tooling.
- **Lint in the `.als` tooling:** flag Glide racks with an unmapped target or an inverted range.

### Fallbacks

- If stepping is audible and in-tick smoothing does not fix it: a JUCE "Glide Filter" plugin (sample-accurate, but only for its own filter).
- If label chains are unworkable on stage: a Max for Live device holding labelled controls only, read by the script by name.

## Setup notes

- Install the Remote Script as a symlink into `User Library/Remote Scripts` so edits apply on a Live restart.
- Control Surface slot: Input and Output set to None.
- Claude desktop runs MCP servers without the shell's `PATH`; use the absolute path to `uv` in its config.
