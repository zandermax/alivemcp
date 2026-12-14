# Glide — tempo-synced macro sweeps

Glide turns any on/off rack macro into a smooth, bar-synced sweep, without Max for Live.

## Setup

1. Put the effect (e.g. Auto Filter) in an Audio Effect Rack.
2. Name a macro **`Glide`** (the trigger). The macro **directly after it** is the target.
3. Map the target macro to the parameter you want to sweep. Set the mapping's
   Min to the "off" position and Max to the "on" position (Min > Max inverts).
4. MIDI-map your pad (toggle) to the trigger macro.

Toggle on → the target sweeps 0 → 127 over the "down" time. Toggle off → back over the "up" time.
Toggling mid-sweep reverses from the current position.

## Timing in the name

| Name          | Down    | Up       |
| ------------- | ------- | -------- |
| `Glide`       | 2 bars  | 1 bar    |
| `Glide 4`     | 4 bars  | 4 bars   |
| `Glide 2/0.5` | 2 bars  | 0.5 bars |
| `Glide 1/0`   | 1 bar   | instant  |

`0` means no fade in that direction. Bar length follows the song tempo and time signature.

## How it works

Glide is a custom behavior (see [LOOM_PORT.md](LOOM_PORT.md#custom-behaviors)). The behavior host calls
`GlideEngine.tick()` from `update_display()` on Live's main thread. It rescans the set
for Glide macros every 2 s and polls trigger values each tick (no listeners). Writes go to the
target macro only; the rack's own macro mapping does the scaling.

## Checking it

- `list_behaviors` shows Glide's setup steps and how many are active.
- `get_active_behaviors` lists each Glide by track with its timing and state (`rest`, `engaging`, `engaged`, `releasing`).
- `get_tick_rate` reports how often the script ticks, which is how often a sweep moves.

## Observed behaviour

On Live 12.4.17, sweeps sounded the same as drawn automation at 8, 1 and 0.25 bars, and one full fade leaves 2 undo steps (target, then trigger).
