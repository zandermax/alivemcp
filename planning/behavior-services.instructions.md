# Brief: plan shared behavior services, quantized Glide, Snap, and install/test docs

You are writing an **implementation plan**, not code. Another agent implements it. Produce `planning/behavior-services-plan.md`.

## Goal

1. Split what every custom behavior needs into shared services, so a new behavior only declares what it matches and what it does.
2. Rebuild Glide on those services with no change in behavior.
3. Add optional quantized start to Glide. **Default: no quantize.**
4. Add a **Snap** control to Glide: a pad toggles whether a Glide fades or changes instantly.
5. Make the installer idempotent for the symlink case.
6. Write user-facing instructions for installing the Remote Script in Live and testing the behaviors.

## Read first

- `CLAUDE.md`: constraints (main thread only, 300-line files, 3.7-compatible syntax, never `--no-verify`), how to add tools.
- `docs/BEHAVIORS.md`: runtime facts measured on Live 12.4.17 and the current behavior contract. Treat its facts as requirements.
- `docs/GLIDE.md`, `docs/LOOM_PORT.md` (Glide v2 plan section).
- Code: `ALiveMCP_Remote/behaviors/` (`host.py`, `registry.py`, `glide/engine.py`, `glide/scanner.py`), `ALiveMCP_Remote/tools/behaviors/behaviors_tools.py`, `ALiveMCP_Remote/__init__.py` (`update_display`).
- Tests: `tests/behaviors/`.

## Current design (summary)

- `BehaviorHost` ticks each registered behavior from `update_display()` (about 10 times per second).
- `GlideEngine` does everything itself: walks the Set every 2 s (`scanner.py`), polls each trigger macro, runs clock-based ramps, writes the target macro, reports state.

## Target design

Four shared services owned by the host, plus thin behaviors:

| Service | Responsibility |
| --- | --- |
| Set index | One walk of the Set per rescan (every 2 s and on demand). Behaviors register macro-name patterns; the index returns matches with track ref, rack, device path, macro index and the parameter objects. |
| Trigger watcher | Polls matched trigger parameters each tick and delivers on/off edge events to the owning behavior. |
| Clock | Tempo, time signature, bar length in seconds, song position in beats, transport state, and the time of the next boundary for a grid (beat, bar, fractions). |
| Animator | Ramps a parameter from its current position to a target over a duration with an optional start time; clock-based progress; reversal from the current position; 0 duration completes on the starting tick; writes only on change, skips `is_enabled == False`, clamps to range; drops dead objects. |

A behavior then declares: `NAME`, self-description (`SUMMARY`, `SETUP`, `CONTROLS`), its name pattern and parser, and handlers (e.g. on match, on trigger edge). Its records for `get_active_behaviors` keep the current shape.

## Quantize requirements

- Opt-in through the Glide name; the plan picks the syntax (suggestion: `Glide 2/0 q1` = next bar, `q1/4` = next beat). No quantize token = start immediately (current behavior).
- On a trigger edge with quantize set and the transport playing, the ramp starts at the next grid boundary; with the transport stopped, immediately.
- A trigger edge while a quantized start is pending replaces the pending start (no double ramps).
- Because ticks arrive about 100 ms apart, back-date a ramp to the exact boundary time so its curve is correct from the first tick that sees it. For 0-length (instant) changes, decide whether to fire on the tick before a boundary that is less than half a tick away, and document the resulting accuracy (about ±50 ms) in `docs/GLIDE.md`.
- Report a pending quantized start in `get_active_behaviors` (e.g. state `waiting`, with the boundary in beats).

## Snap requirements

- Optional macro named `Snap` (case-insensitive, word boundary), placed directly after a Glide's target. The user MIDI-maps a toggle pad to it.
- Snap off: the Glide uses the timing from its name (current behavior). Snap on: changes are instant in both directions, as if the name were `Glide 0/0`.
- Turning Snap on during a fade completes that fade immediately (jump to its destination).
- Snap applies at the moment of a trigger edge; decide and document how it combines with a pending quantized start (suggestion: the start stays quantized, the change itself is instant).
- No Snap macro = current behavior. Report Snap state in `get_active_behaviors` (e.g. `settings.snap`) and list it in Glide's `CONTROLS`.
- Design note: Snap should be a generic per-instance modifier the services support, so future behaviors can offer it the same way.

## Installer requirements

Current state: `installer/_remote_script.py` symlinks by default (copy on Windows) and warns when an installed copy has a different `__version__`, but when a correct symlink already exists it still asks "update / skip" and then the install mode again.

- Already a symlink to this repo's `ALiveMCP_Remote`: report "already linked" and change nothing.
- A symlink to a different path (another clone): show both paths and offer to relink.
- A copied folder: offer to replace it with a symlink (default yes); mention the stale version when it differs.
- Not installed: symlink.
- A non-interactive path for scripts and repeat runs (e.g. `python3 install.py --yes` or a `make install-live` target) that applies the defaults above.
- End by printing the remaining manual steps (Control Surface slot, Live restart, MCP client config).
- Tests in `tests/installer/` for each case, using temporary directories.

## Install and test documentation

One user-facing guide (the plan picks the file; extending `docs/INSTALLATION.md` or a new `docs/GETTING_STARTED.md` both work), short and in order:

1. Install: run the installer; what "already linked" means; Windows caveat.
2. Enable in Live: Preferences → Link, Tempo & MIDI → Control Surface = `ALiveMCP_Remote`, Input and Output = None; restart Live.
3. MCP client: Claude Desktop config with the absolute `uv` path; quit and reopen the app.
4. Verify: `ping` (script version), `health_check` (Live and Python version), `get_tick_rate` (about 10 per second).
5. Set up a first Glide (rack, macro names, mapping Min/Max, MIDI-mapping a pad), linking to `docs/GLIDE.md` for details.
6. Test checklist the user runs in Live: fade on and off, `0` = instant, Snap on/off and mid-fade, quantize from an early and a late press, transport stopped, undo steps per fade, `list_behaviors` and `get_active_behaviors` output.
7. Troubleshooting for the failures seen so far: Live running an old copy (version mismatch), MCP server not starting (bare `uv`, unpinned SDK major), macro mapping direction inverted.

## Constraints

- Glide must behave exactly as today when no quantize token is present: all existing Glide tests pass unchanged or with only mechanical import changes.
- Main thread only. Do not write to the Set from Live listener callbacks.
- Each new file has one responsibility and stays under 300 lines.
- No new MCP tools unless the plan justifies one; keep `list_behaviors` and `get_active_behaviors` output backward compatible.

## Decisions the plan must make (and justify)

- **Trigger timing:** pure polling, or a hybrid where a value listener on each trigger only records the exact press time and the tick applies it. The hybrid improves quantize decisions near boundaries; it adds listener registration and cleanup on every rescan and on `disconnect()`.
- **Instance keys:** current keys use track name + device path + macro index; renaming or moving a track resets state. Keep, or propose something sturdier.
- **Service interfaces:** method names and data shapes, small enough to test with plain fakes and an injectable clock.
- **Where patterns and parsing live** (behavior vs Set index).

## Plan contents

- Ordered steps. Each step leaves the test suite green and is one commit.
- Per step: files created or changed, tests added, and the checks to run (`make test`, `ruff`, `scripts/check_file_length.py`, `maint/verify_docs_tools.py`, `scripts/generate_from_wiki.py --check`).
- Version bumps (`ALiveMCP_Remote/__init__.py`).
- Doc updates: `docs/BEHAVIORS.md` (new contract and services), `docs/GLIDE.md` (quantize syntax and accuracy), `docs/LOOM_PORT.md` (what loom must port).
- A final **user verification** step, done by the user in Live and following the new install-and-test guide: Glide without quantize or Snap unchanged; `q1` starts on the next bar from an early and a late press; pending start replaced by a second press; transport stopped = immediate; `get_active_behaviors` shows `waiting`; Snap on gives instant changes and completes a running fade; the installer reports "already linked" on a second run.

## Out of scope

Glide v2 knobs (Down/Up/Curve), label chains, status bar summaries. The service design should make them easy to add later; the plan can note how.
