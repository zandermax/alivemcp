# Writing custom behaviors

A custom behavior is code that runs inside Live on every script tick and is switched on by how a Set is built (rack and macro names), not by an MCP call. Glide is the reference implementation: [GLIDE.md](GLIDE.md), code in `ALiveMCP_Remote/behaviors/glide/`.

Make a **behavior** when something must keep happening while nobody is calling the MCP, for example during a live performance. Make a **tool** when the action is a one-off request.

Related: [LOOM_PORT.md](LOOM_PORT.md) (what exists and what to port), [ARCHITECTURE.md](ARCHITECTURE.md) (threading and the command queue).

## Runtime facts

Measured on Live 12.4.17 Suite, macOS, Python 3.11.6 (`health_check`, `get_tick_rate`):

- **Tick rate:** Live calls `update_display()` about **10 times per second** (intervals of 96–103 ms). A behavior gets one chance per tick to read and write. Re-measure with `get_tick_rate`; nothing guarantees this rate.
- **Drive motion by the clock, not by counting ticks.** Compute progress from `time.time()` at each tick so a slow or uneven tick changes the step count, never the duration.
- **10 writes per second is enough for parameter sweeps.** A Glide sweep of EQ Eight's low-pass frequency, driven through a macro, sounded the same as drawn automation even over a quarter bar. Live smooths parameter changes between writes.
- **Undo groups repeated writes.** One complete Glide fade left 2 undo steps (the target, then the trigger), not one per tick. No `begin_gesture()` / `end_gesture()` wrapping was needed.
- **Main thread only.** `tick()` runs after up to 5 queued MCP commands in the same `update_display()` call. Long work in `tick()` delays both the behavior and MCP responses.
- **Poll instead of listening.** Reading a handful of values per tick is cheap, and it avoids the "Changes cannot be triggered by notifications" error that any write from a listener callback raises.
- **Objects disappear.** Tracks, devices and racks can be deleted between ticks. Catch errors per instance, drop the instance, and let the next rescan find it again if it still exists. Rescan on a timer (Glide: every 2 s); walking the whole Set every tick is wasteful.

## Set conventions

- **Use rack macros as the control surface.** The user names and MIDI-maps macros in Live; the behavior only reads and writes macro values. The macro mapping's Min/Max then sets range and direction without any code.
- **Find instances by macro name.** Match case-insensitively at a word boundary (`^\s*glide\b`), and skip `Chain Selector`, which sits in the same parameter list as the macros.
- **Scripts cannot rename macros.** `DeviceParameter.name` has no setter.
- **Writable text and state for feedback:** `Chain.name`, `Chain.color` / `color_index`, `Chain.mute`, `Device.name`, `RackDevice.is_showing_chains`. Use these for labels (see the Glide v2 label-chain plan in LOOM_PORT.md).
- **Not reachable:** Info View text and track or clip annotations have no members in the API. Static help text can only be written into `.als` / `.adg` files offline.
- **Writes:** skip parameters whose `is_enabled` is false (they are macro-mapped or disabled by Max), clamp to `[min, max]` (Live raises on out-of-range values), and write only when the value changes.
- **Check unknown members first:** `introspect_live_class` lists what a class exposes in the running Live, with a settable flag per property.

## Behavior contract

Register the class in `behaviors/registry.py` (`BEHAVIOR_TYPES`). `BehaviorHost` creates one instance per class with `(song, log)` and ticks it from `update_display()`; one behavior raising never stops the others, and a repeated identical error is logged once.

| Member | Contract |
| --- | --- |
| `NAME` | Stable id, e.g. `glide` |
| `SUMMARY`, `SETUP`, `CONTROLS` | Self-description shown by `list_behaviors`: one line, setup steps, `{macro, role}` controls |
| `tick()` | One step; main thread; must be fast |
| `rescan()` | Re-find instances now (called before every `get_active_behaviors` answer) |
| `describe()` | The self-description plus `active_count` |
| `instances()` | JSON-ready records: `behavior`, `track {kind, index, name}`, `device {name, path}`, `trigger`, `target`, `settings`, `state`, `position` |

## Adding a behavior

1. Create `behaviors/<name>/` with a scanner (find instances in the Set) and an engine (the class above). Keep each file under 300 lines.
2. Add the class to `BEHAVIOR_TYPES`.
3. Write tests with plain fake classes for params, racks and tracks (real numbers, not `MagicMock`) and an injectable clock, as in `tests/behaviors/test_glide_engine.py`.
4. Add a user page (like GLIDE.md) and an entry in LOOM_PORT.md.
5. Check in Live: `list_behaviors` and `get_active_behaviors` find it; listen to it; run it once and count undo steps.
