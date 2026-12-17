---
status: in_progress
mode: interactive
canonical_location: planning/behavior-services-plan.md
last_updated: 2026-12-16
current_phase: Phase 3 complete (checkpoint)
current_step: Phase 3 User Test (awaiting Live evidence)
next_action: User runs the Phase 3 Live User Test (Glide 2/1 fade on/off and mid-fade reversal) and reports Passed or Issues found; record as user evidence before Phase 4.
blockers: none
plan_checker_review:
  verdict: ready
  cycle: 1 of 2
  fingerprint: 706fa66415846d3c834ee826b403053d45e1a47854bdaa15be39b38531090049
  reviewed_at: 2026-12-16T00:33:00+01:00
  phase_3_approval: user "approve" 2026-12-17T23:50 (fingerprint 00669c6174d9911f6ac47d424368a4c9cb452ebf29b270c41552a54d379a9e85)
  phase_2_approval: user "approve" 2026-12-16T18:42 (fingerprint 81c940b3f5224999b8e0d6898cea1046073b56b2f949dc8daf867a8d39635694)
  phase_1_approval: user instruction "Start!" 2026-12-16T00:30
  execution_notes: "git add -- <new paths> before commit; run ruff format on changed files before Checks (hook reformats); keep new test files <=300 lines; P1.S3 passes services as cls(song, log, services); host skips Set walk when no patterns are registered"
  cycle_0: "not-ready 2026-12-16T00:20:52+01:00 (E1-E6, W1-W10); repaired 2026-12-16 with user decisions D1=(b) local per-step commits, D2=(a) single bump in P7.S3"
  fingerprint_method: SHA-256 of LF-normalized body from H1 through Phase 7 Checkpoint, excluding frontmatter and Progress Log; status markers normalized to [ ]; trailing whitespace stripped; blank-line runs collapsed
---

# Shared Behavior Services and Glide Quantize/Snap Plan

## Plan Metadata

- Delegation: single agent (the work has ordered repository boundaries and should be reviewed and executed dependency-first).
- Storage: planning/behavior-services-plan.md
- Goal: split behavior infrastructure into host-owned reusable services, migrate Glide without changing its existing behavior, add opt-in quantized starts and optional Snap, make the installer idempotent, and document installation and Live verification.
- Success criteria:
  - Existing Glide tests pass unchanged except mechanical import or interface migrations.
  - The Set is walked once per rescan and on demand, with matching behavior patterns owned by the Set index.
  - Quantized starts, pending-start replacement, Snap, and transport-stopped behavior are covered by pure-Python tests.
  - Installer repeat runs and symlink/copy/different-link cases are covered by temporary-directory tests.
  - Installation and Live test guidance are complete and accessible from existing documentation.
  - New and modified non-test Python files (`ALiveMCP_Remote/`, `installer/`, `scripts/`, `maint/`, top-level `*.py`; `tests/` and `examples/` excluded, matching the pre-commit hook) remain no more than 300 lines, verified by `LENGTH_CHECK`.
  - Python 3.7 syntax compatibility is enforced only by ruff `target-version = "py37"` (no 3.7 interpreter available); true 3.7 runtime compatibility is unverified until Live testing.
- Standard commands:
  - `LENGTH_CHECK` = `python3 scripts/check_file_length.py $(find ALiveMCP_Remote installer scripts maint -name '*.py') *.py` (the script checks only argv paths; running it with no arguments checks nothing).
  - Tests and lint use `.venv/bin/pytest` / `.venv/bin/ruff`; `make test` already prefers `.venv/bin/pytest`.
- Constraints and assumptions:
  - All Set reads and writes remain in `update_display()` on Live's main thread.
  - No new MCP tools or backward-incompatible changes to `list_behaviors` or `get_active_behaviors`.
  - Quantize syntax is `Glide 2/0 q1` for next bar and `Glide 2/0 q1/4` for next beat. Grid syntax is documented and `q` without a quantization remains opt-in immediate behavior.
  - Instance identity, Snap, and trigger timing decisions are fixed below before implementation.
  - Version bump and documentation version references are evaluated as part of Phase 7.

## Execution Protocol

1. Resume the active incomplete step: unresolved `[?]` or `[!]` takes precedence, then `[-]`, then the first dependency-ready `[ ]` in the current phase. Keep frontmatter synchronized.
2. Status markers: `[ ]` pending, `[-]` in progress, `[x]` complete, `[!]` blocked, `[?]` awaiting user.
3. Elaborate a phase's steps only immediately before it starts; interactive mode requires explicit approval of that phase's concrete steps before execution.
4. Phase boundaries are revisable; if evidence changes the design, record the decision and rationale in the plan.
5. Mark a step `[x]` only after running and recording its narrow Check. Interactive mode stops for user-test evidence whenever Live or credentials are involved.
6. Persist state before implementation, on handoff or block, and after every verified step. Frontmatter owns mutable state; step entries own evidence.
7. If a step's premise proves false or needs changes outside scope, mark it `[!]`, record evidence, and ask for guidance rather than improvising.
8. Git: the user granted (2026-12-16) one local commit per verified implementation step on the current branch. Git inspection is limited to what that commit needs. Never branch, push, amend, rebase, reset, checkout, restore, or run other destructive Git commands. Commit with explicit paths (`git commit -m ... -- <paths>`) so unrelated staged files are excluded; never bypass hooks.
9. Each implementation step leaves the applicable suite green and produces one commit after its Check passes. A step commit contains only that step's files, tests, and the plan's evidence update; do not combine steps.
10. Phase gate: run the phase's full Validation, compare against Completion criteria, and stop for the interactive checkpoint. No phase boundary starts itself.
11. On phase completion, compact each step to a one-line Check/result record and remove command/outcome duplication from Progress Log.
12. A step or phase is not complete until expected output is persistent and verified.

## Decisions

- Trigger timing: use pure polling for trigger-edge detection, matching the current engine. Rationale (unmeasured; no jitter measurement exists): polling at the ~100 ms `update_display()` tick avoids listener lifecycle and "Changes cannot be triggered by notifications" issues, and a pending quantized start can be replaced correctly at tick edge. State this in the code and tests.
- Instance keys: the current key (`scanner._pairs_in_rack`) is `track_name|device_path|macro_index`. From Phase 3 the key becomes `track_kind|track_index|device_path|macro_index`, so renaming a track no longer resets state; moving/reordering tracks or devices still remaps. Live object identity is not used (stability unverified). P3.S3 adds a rename test. Records keep the same JSON fields.
- Set index interface:
  - `SetIndex(song)`; `register(name, pattern)` takes a compiled regex matched against macro names; `rescan()` walks all tracks and rack devices once and returns and stores `{name: [match, ...]}`; `matches(name)` returns the last result. `song=None` yields empty results.
  - Each match is a dict `{"track": {"kind", "index", "name"}, "device": {"name": str, "path": str}, "rack": rack, "trigger": parameter, "target": parameter, "macro_index": int}`; a `"snap"` entry is added in Phase 5. A macro with no following macro, or whose next macro is `Chain Selector`, is not a match (same rules as today's scanner).
  - Behaviors register macro-name patterns and own name parsing; the index returns parameter objects only.
  - The traversal helpers `_all_tracks`/`_walk_devices` move from `glide/scanner.py` into `services/set_index.py` (as `all_tracks`/`walk_devices`), and `scanner.py` imports them so its output is unchanged until Phase 3.
- Rescan ownership: `BehaviorHost` owns a 2.0 s rescan timer for `SetIndex` from Phase 1 and `active(rescan=True)` also calls `SetIndex.rescan()`. Glide keeps its own 2.0 s scan until Phase 3, so the single-walk success criterion is reached in Phase 3.
- Trigger watcher interface: `TriggerWatcher.watch(key, parameter)`, `retain(keys)` (forget keys not present after a rescan), `tick()` reads values and returns a list of `(key, "on"|"off")` edges only for keys whose on-state changed since the previous read. On-state is `value > (min + max) / 2`. The first read after `watch` records state without emitting. A parameter that raises on read is dropped and reported via the host log. No Live notifications or Set writes.
- Clock interface: inject an object providing `wall_now()`, `tempo`, `time_signature`, `transport_is_playing`, `song_position_beats`, `bar_length_seconds`, and `grid_boundary(grid)`; a plain fake provides fixed values.
- Animator interface: `set_target(key, parameter, target_position, duration_seconds, start_at=None, snap=False)`, `tick(now)`, `cancel(key)`, `state(key)`, and `rescan()`/`drop_dead` support. It writes only in `_write` when enabled and changed, clamps range, drops dead objects, supports 0-duration completion on the starting tick, and reverses from the current written position.
- Quantize syntax:
  - `q1` means next bar.
  - `q1/4` means next beat.
  - Future grid fractions are parsed from the denominator.
  - With no quantize token, behavior is byte-for-byte equivalent to the current timing semantics.
- Quantized start: a pending start remains quantized even when Snap is on. Snap controls whether the movement is instantaneous at the boundary; a Snap macro found directly after the target is read at the trigger edge. Turning Snap on while a fade runs completes the active fade immediately. Turning Snap on before a pending quantized edge keeps that pending edge and makes the eventual change instant.
- 0-length accuracy: at boundaries less than half a 100 ms tick from a tick, an instant target may fire one tick early or late. Document approximately +/-50 ms after Live verification.
- Service ownership: `BehaviorHost` owns `SetIndex`, `TriggerWatcher`, `Clock`, and `Animator`; behaviors receive these in constructors and declare only matching patterns, parsing, setup metadata, and handlers.
- Installer `--yes` policy: a correct local symlink is unchanged and prints `already linked`; a symlink to another clone is relinked to this repo; a copied folder is replaced by a symlink on macOS/Linux and by the existing copy default on Windows unless Developer Mode is available. This conservative policy is explicit and testable.
- Malformed quantize syntax: ignore the quantize suffix and log no ramp-start change; existing Glide timing remains immediate. Unsupported grid fractions are not scheduled.
- Live evidence: each user test record contains `phase`, `build/version`, `action`, `observed output/state`, and `result=pass|fail|blocked`; unit-test success alone never converts a Live checkpoint to pass.
- Version strategy (user decision D2, 2026-12-16): bump exactly once, in P7.S3. The authoritative version is `__version__` in `ALiveMCP_Remote/__init__.py` (currently 1.10.4; the one `scripts/check_version_bump.sh` checks). `pyproject.toml` (2.0.0) is not changed unless P7 elaboration finds an existing sync convention; if unclear, ask the user then. The bump size (minor vs patch) is decided at P7 elaboration.

## Deferred Items

- Glide v2 Down/Up/Curve knobs and label chains remain out of scope; the shared services must accept them later without changing host ownership or output shape.
- Third-party behavior migration examples are future work; only Glide migrates in this plan.
- Live 11 compatibility verification remains manual unless the available test environment adds it; the plan enforces Python 3.7 syntax but cannot replace Live verification.

## Phase 1: Shared Set and Trigger Infrastructure

### Tangible output

Host-owned Set index and trigger watcher, with plain-fake tests, while Glide continues to run through its existing scanner and engine.

### Completion criteria

- `SetIndex` exists in `behaviors/services/`, is owned by `BehaviorHost`, rescans on the host's 2.0 s timer and on `active(rescan=True)`, and is covered by tests (nested chains, return chains, return/master tracks, Chain Selector skip, `song=None`). The single Set walk is reached in Phase 3, when Glide stops scanning.
- Behavior patterns are registered on the Set index and return match records without scanner-specific naming logic.
- Trigger edges are emitted only on on-state changes and no Live notifications are used.
- Existing behavior tests remain green with unchanged assertions; `glide/scanner.py` output is unchanged.

### Context

- Relevant files: `ALiveMCP_Remote/behaviors/host.py`, `behaviors/glide/scanner.py`, `tests/behaviors/` (fakes `Param`, `Rack`, `Track`, `Song` in `test_glide_engine.py`). `behaviors/registry.py` does not change in Phase 1.
- Preserve `BehaviorHost` isolation: one behavior exception must not stop another.
- Existing host tests build `BehaviorHost(None, log, (FakeBehavior,))` and the host calls `cls(song, log)`; that must keep working.
- The Set index must remain read-only and main-thread-only.

### Dependencies and risks

- Depends on no preceding code.
- Risk: Live rack parameter objects and nested chain collections differ in edge states. Use plain fakes and exception/drop behavior per match.
- Recovery: keep old scanner available until Phase 3 migration is complete.

### Steps

- [x] P1.S1: Add `ALiveMCP_Remote/behaviors/services/__init__.py` and `services/set_index.py` implementing the `SetIndex` interface in Decisions; move `_all_tracks`/`_walk_devices` there as `all_tracks`/`walk_devices` and make `glide/scanner.py` import them (no output change). No host change in this step.
  - Files: `behaviors/services/__init__.py`, `behaviors/services/set_index.py`, `behaviors/glide/scanner.py`, new `tests/behaviors/test_set_index.py`.
  - Check: step; `.venv/bin/pytest -q tests/behaviors/test_set_index.py tests/behaviors/test_glide_engine.py tests/behaviors/test_behavior_host_and_tools.py`, `.venv/bin/ruff check .`, and `LENGTH_CHECK`.
  - Depends: none.
  - Evidence: 2026-12-16 pytest (with --no-cov) 26 passed; ruff check All checks passed; LENGTH_CHECK exit 0.
  - Group: P1A
  - Tier: standard
- [x] P1.S2: Add `ALiveMCP_Remote/behaviors/services/trigger_watcher.py` implementing the `TriggerWatcher` interface in Decisions (on/off edges only, emitted only from `tick()`, first read silent, dead parameters dropped and logged).
  - Files: `behaviors/services/trigger_watcher.py`, new `tests/behaviors/test_trigger_watcher.py`.
  - Check: step; `.venv/bin/pytest -q tests/behaviors/test_trigger_watcher.py`, `.venv/bin/ruff check .`, and `LENGTH_CHECK`.
  - Depends: P1.S1.
  - Evidence: 2026-12-16 pytest (with --no-cov) 4 passed; ruff check All checks passed; LENGTH_CHECK exit 0. Added `is_on(key)` accessor; re-watching a key keeps state.
  - Group: P1B
  - Tier: standard
- [x] P1.S3: Make `BehaviorHost` own services: accept an optional `clock=time.time`; build one shared `SetIndex(song)`; rescan it on a 2.0 s timer in `tick()` and in `active(rescan=True)`; pass a services bundle (`set_index`, `log`, and a per-behavior `TriggerWatcher`) only to behavior classes declaring `USES_SERVICES = True` (others still get `cls(song, log)`). Set-index rescan failures are logged once and never stop behavior ticks. Glide stays on its legacy scanner.
  - Files: `behaviors/host.py`; `tests/behaviors/test_behavior_host_and_tools.py`.
  - Check: phase; `make test`, `.venv/bin/ruff check .`, and `LENGTH_CHECK`.
  - Depends: P1.S1, P1.S2.
  - Evidence: 2026-12-16 make test 1070 passed (host.py, set_index.py, trigger_watcher.py 100% coverage); ruff check All checks passed; LENGTH_CHECK exit 0. Phase 1 Validation satisfied by this run (make test includes tests/behaviors/).
  - Group: P1S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `.venv/bin/ruff check .`
- `LENGTH_CHECK`
- `.venv/bin/pytest -q tests/behaviors/`

### Checkpoint

- No independent Live user test yet (Glide behavior is unchanged in Phase 1).
- After Phase 1: user reviews the validation output and confirms before Phase 2 steps are elaborated or executed.

## Phase 2: Injectable Clock and Animator

### Tangible output

Host-owned clock and animator services, with deterministic tests for tempo/signature boundaries, reversal, zero-duration changes, disabled parameters, range clamping, writes only on change, and dead-object cleanup.

### Completion criteria

- Clock exposes tempo, signature, transport, song position, and next-grid boundary using an injected wall clock.
- Animator can complete 0-duration ramps on the starting tick and reverse from current position.
- No service writes through a socket or listener callback.

### Context

- Implement only standard-library, Python 3.7-compatible code.
- Put service interfaces under `ALiveMCP_Remote/behaviors/services/` with one responsibility per file.
- Animator must never write an unchanged or disabled parameter.
- Live sources (per lom-schema `docs/lom/song.md`): `song.tempo`, `song.signature_numerator`/`signature_denominator`, `song.is_playing` (bool), `song.current_song_time` (float, quarter-note beats from Arrangement start). Reads only; Clock never writes the song.
- Clock semantics (elaborated 2026-12-16):
  - `Clock(song, wall=time.time)`. Missing or zero values fall back to 120 BPM and 4/4; `song=None` means stopped at beat 0.
  - `beats_per_bar = numerator * 4 / denominator`; `bar_length_seconds = beats_per_bar * 60 / tempo` (matches today's `GlideEngine._bar_seconds`); `beat_length_seconds = 60 / tempo`.
  - `grid_boundary(grid_beats)` takes a grid in quarter-note beats (Glide later maps `q1` to `beats_per_bar` and `q1/4` to `1.0`). It returns `None` when the transport is stopped or the grid is not positive. Otherwise it returns `(boundary_beats, wall_time_at_boundary)`, where the boundary is the next multiple of the grid at or after the song position, with a 1e-6-beat tolerance so a position on the boundary counts as now. Bars are aligned to beat 0; mid-Set signature changes are unverified and left to Phase 4 Live tests.
- Animator semantics (elaborated 2026-12-16):
  - `Animator(wall=time.time, log=None)`. Positions are normalized 0..1 over the parameter's `min..max`.
  - `set_target(key, parameter, target_position, duration_seconds, start_at=None, snap=False)` starts from the key's current position (its last written value if ramping, otherwise the parameter's current value). `start_at` defaults to now and may be in the past (back-dated) or the future (pending). `snap=True` forces duration 0.
  - `tick(now=None)`: pending ramps (now before `start_at`) write nothing. Active ramps interpolate linearly; a duration ≤ 0 or progress ≥ 1 completes on that tick. Idle keys follow the parameter's current value (manual tweaks). A write is skipped when the parameter is disabled (`is_enabled` false) or the value is unchanged within 1e-6, and values are clamped to `min..max`. Any exception on read or write drops that key, logs it, and leaves other keys running. `tick` returns the keys dropped.
  - `cancel(key)` stops a ramp where it is. `retain(keys)` forgets other keys. `state(key)` returns `None` or a dict `{"position", "from", "to", "start_at", "duration", "ramping", "pending"}`.
  - The Animator does not scale duration by distance; behaviors decide durations, as Glide does today.

### Dependencies and risks

- Depends on Phase 1 service ownership and stable match/key shapes.
- Risk: wall-clock and song-position sources diverge near boundaries. Clock tests use injected values and no Live API assumptions.
- Recovery: retain the existing `_GlideState` until Glide is migrated in Phase 3.

### Steps

- [x] P2.S1: Create `ALiveMCP_Remote/behaviors/services/clock.py` implementing the Clock semantics above.
  - Files: `behaviors/services/clock.py`; new `tests/behaviors/test_clock.py` (tempo/signature fallbacks, 4/4 and 6/8 bar length, bar and beat boundaries early/on/late, stopped transport, non-positive grid, `song=None`).
  - Check: step; `.venv/bin/pytest -q --no-cov tests/behaviors/test_clock.py`, `.venv/bin/ruff check .`, and `LENGTH_CHECK`.
  - Depends: P1.S3.
  - Evidence: 2026-12-16 pytest 6 passed (first run caught an on-boundary wait of 1e-7 beats; fixed so within-tolerance returns wall now); ruff check All checks passed; LENGTH_CHECK exit 0.
  - Group: P2S1 (single-agent; no parallel sibling)
  - Tier: standard
- [x] P2.S2: Create `ALiveMCP_Remote/behaviors/services/animator.py` implementing the Animator semantics above.
  - Files: `behaviors/services/animator.py`; new `tests/behaviors/test_animator.py` (linear ramp, mid-ramp reversal from current position, 0-duration and snap completing on the starting tick, pending start writes nothing then starts, back-dated start, idle follow, disabled skip, clamping, change-only writes, dead-parameter drop isolation, cancel/retain/state).
  - Check: step; `.venv/bin/pytest -q --no-cov tests/behaviors/test_animator.py`, `.venv/bin/ruff check .`, and `LENGTH_CHECK`.
  - Depends: P2.S1.
  - Evidence: 2026-12-16 pytest 9 passed; ruff check All checks passed; LENGTH_CHECK exit 0.
  - Group: P2S2 (single-agent; no parallel sibling)
  - Tier: deep
- [x] P2.S3: In `BehaviorHost`, build one shared `Clock(song, wall=clock)` and add `clock` (shared) and `animator` (one `Animator(wall=clock, log=log)` per behavior) to `Services`. Test that the injected wall clock reaches both and that animators are per-behavior. Glide stays unchanged.
  - Files: `behaviors/host.py`; `tests/behaviors/test_behavior_host_and_tools.py`.
  - Check: phase; `make test`, `.venv/bin/ruff check .`, and `LENGTH_CHECK`.
  - Depends: P2.S1, P2.S2.
  - Evidence: 2026-12-16 make test 1086 passed (host 100%, animator 99%, clock 96%; uncovered lines are defensive zero-span/non-numeric branches); ruff check All checks passed; LENGTH_CHECK exit 0. Phase 2 Validation satisfied by this run.
  - Group: P2S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `.venv/bin/ruff check .`
- `LENGTH_CHECK`
- Focused pure-Python clock/animator tests.

### Checkpoint

- No independent Live user test yet.
- User review: approve concrete Phase 2 steps and validation output.

## Phase 3: Thin Glide Migration

### Tangible output

Glide becomes a thin behavior declaration and handler layer backed by SetIndex, TriggerWatcher, Clock, and Animator. Existing timing and output behavior remains unchanged.

### Completion criteria

- Existing Glide tests pass unchanged except mechanical import changes.
- Glide owns name parsing and controls metadata, not Set walking or parameter animation internals.
- Existing `settings.on_bars/off_bars`, state names, track/device/target records, and active counts remain backward compatible.

### Context

- Migrate `behaviors/glide/scanner.py` and `behaviors/glide/engine.py` in-place or split files while keeping one responsibility and <=300 lines.
- Keep 2-second rescans and no-name-quantize behavior.
- Instance keys follow the decision in this plan.

### Dependencies and risks

- Depends on passing Phases 1 and 2.
- Risk: migration can silently alter ramp reversal or idle follow. Preserve those tests first and add mechanical parity assertions.
- Recovery: keep the service interfaces small enough to support fallback in one commit.
- Migration design (elaborated 2026-12-16):
  - `GlideEngine` sets `USES_SERVICES = True`, takes `(song, log, services)`, and registers `GLIDE_PATTERN` (`^\s*glide\b`, case-insensitive) on `services.set_index`. The host's 2.0 s timer and `active(rescan=True)` drive Set walks. `RESCAN_SECONDS` and `find_glide_pairs` usage leave the engine.
  - `SetIndex` gains a `generation` counter, incremented on each rescan. Glide rebuilds its pairs (via `scanner.pairs_from_matches`) when the generation changes, either in `tick()` or in `rescan()`. Pair-set change logging is unchanged.
  - `scanner.py` keeps `parse_glide_name`, `GlidePair`, and the docstring, and adds `pairs_from_matches(matches)`. `find_glide_pairs(song)` stays as a wrapper over a one-off `SetIndex`, so the existing scanner tests run unchanged.
  - From P3.S2, `TriggerWatcher` supplies on/off edges and `Animator` owns ramps. Per tick: `triggers.tick()`; for each edge, compute the duration as `bars × clock.bar_length_seconds × |to − pos|` and call `animator.set_target(key, target, to, duration)`; then `animator.tick()`. A pair is dropped (and logged as today) when the watcher drops its trigger or `animator.tick()` returns its key. State names: `engaging`/`releasing` while a ramp is running (by direction), otherwise `engaged`/`rest` from the watcher's on-state. Position comes from the animator state, or from the target's current value before any ramp.
  - Test changes allowed as mechanical interface migration: `_setup` builds `BehaviorHost(song, log, (GlideEngine,), clock=clock)`, takes `host.behaviors[0]`, and runs the first `host.tick()` (this replaces the first `engine.tick()`, which used to rescan). The deleted-object test makes the fake trigger raise on `value` instead of replacing `engine._pairs[0].trigger`. All other assertions stay byte-identical.

### Steps

- [x] P3.S1: Add `SetIndex.generation`; add `GLIDE_PATTERN`, `pairs_from_matches`, and the `SetIndex`-backed `find_glide_pairs` to `scanner.py`; make `GlideEngine` a service behavior that syncs pairs from the index instead of walking the Set. Keep `_GlideState` and the old key in this step.
  - Files: `behaviors/services/set_index.py`, `behaviors/glide/scanner.py`, `behaviors/glide/engine.py`, `tests/behaviors/test_set_index.py` (generation), `tests/behaviors/test_glide_engine.py` (`_setup` only).
  - Check: step; `.venv/bin/pytest -q --no-cov tests/behaviors/`, `.venv/bin/ruff check .`, and `LENGTH_CHECK`.
  - Depends: P2.S3.
  - Evidence: 2026-12-17 pytest tests/behaviors 51 passed; ruff check All checks passed; LENGTH_CHECK exit 0. Sync failures keep previous pairs and log "Glide scan failed" (as before).
  - Group: P3S1 (single-agent; no parallel sibling)
  - Tier: standard
- [x] P3.S2: Replace `_GlideState`, `_is_on`, `_normalized`, `_write`, and `_bar_seconds` in the engine with `TriggerWatcher`, `Animator`, and `Clock`, as described above, preserving idle follow, reversal, 0-bars, and drop-on-dead behavior.
  - Files: `behaviors/glide/engine.py`; `tests/behaviors/test_glide_engine.py` (deleted-object test only).
  - Check: step; `.venv/bin/pytest -q --no-cov tests/behaviors/`, `.venv/bin/ruff check .`, and `LENGTH_CHECK`.
  - Depends: P3.S1.
  - Evidence: 2026-12-17 pytest tests/behaviors 52 passed; ruff check All checks passed; LENGTH_CHECK exit 0; Glide test diff since e0ff002 is only `_setup` + deleted-object test. Parity fix: `TriggerWatcher.watch` now reads a new key's state immediately (silently), so a toggle between an `active()` rescan and the next tick is still an edge, as with the old engine (new watcher test added).
  - Group: P3S2 (single-agent; no parallel sibling)
  - Tier: deep
- [x] P3.S3: Switch the pair key to `kind|index|path|macro_index`. Add tests asserting the full instance record for the rest, engaging, engaged and releasing states, a host `active()` record through the real `GlideEngine`, and that renaming a track keeps a running ramp's state across a rescan.
  - Files: `behaviors/glide/scanner.py`; `tests/behaviors/test_glide_engine.py`.
  - Check: phase; `make test`, `.venv/bin/ruff check .`, and `LENGTH_CHECK`.
  - Depends: P3.S1, P3.S2.
  - Evidence: 2026-12-17 make test 1091 passed (glide/engine 91%; uncovered lines are defensive); ruff check All checks passed; LENGTH_CHECK exit 0. Rename test fails under the old name-based key (verified via in-memory patch) and passes with the new key. Added deleted-target-mid-ramp drop test. Phase 3 Validation satisfied by this run.
  - Group: P3S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `.venv/bin/ruff check .`
- `LENGTH_CHECK`
- Existing `tests/behaviors/test_glide_engine.py` plus host/tool tests.

### Checkpoint

- User Test, after a usable Live build: "In Live, verify Glide 2/1 without quantize or Snap still fades on/off and reverses mid-fade as before."
- Report only the actual observed behavior. No checkpoint tests should claim pass without user evidence.

## Phase 4: Quantized Glide Starts

### Tangible output

Opt-in quantized parsing and pending-start state, including bar/beat boundaries and transport-stopped immediate starts.

### Completion criteria

- `q1` and `q1/4` parse only with Glide timing syntax.
- Transport playing schedules next boundary and reports `waiting` plus boundary beats.
- A second trigger edge replaces the pending start.
- Transport stopped starts immediately.
- A trigger during an existing ramp retains reversal behavior outside pending quantization.
- 0-duration quantized starts use and document +/-50 ms boundary accuracy.

### Context

- Add Quantize parsing under Glide, consume Clock boundary values, and keep behavior output backward compatible.
- Pending state belongs to the Glide instance, not a host-level MCP action.

### Dependencies and risks

- Depends on passing Phase 3.
- Risk: boundary interpretation differs across Live time-signature and playhead representations. Pure-fake tests establish exact boundaries before Live validation.
- Recovery: if Live reports unreliable song position, stop at pending-state tests and mark Live verification blocked rather than guessing.

### Steps

- [ ] P4.S1: Extend Glide parsing with `q1`, `q1/4`, and malformed-token fallback while preserving no-quantize parsing output.
  - Files: Glide scanner/parsing tests.
  - Check: step; focused parser tests plus existing Glide tests.
  - Depends: P3.S3.
  - Group: P4S1 (single-agent; no parallel sibling)
  - Tier: standard
- [ ] P4.S2: Add pending quantized starts to Glide using Clock boundaries; back-date progress to the exact boundary and replace pending state on a later trigger edge.
  - Files: Glide engine; quantize tests.
  - Check: step; focused quantize tests for early/late, replacement, and stopped transport.
  - Depends: P4.S1.
  - Group: P4S2 (single-agent; no parallel sibling)
  - Tier: deep
- [ ] P4.S3: Report `state=waiting`, boundary beats, and existing backward-compatible fields without new MCP tools.
  - Files: Glide engine; behavior host/tool tests.
  - Check: phase; `make test`, `.venv/bin/ruff check .`, `LENGTH_CHECK`.
  - Depends: P4.S2.
  - Group: P4S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `.venv/bin/ruff check .`
- `LENGTH_CHECK`
- Focused quantize tests for early/late press, replacement, stopped transport, and pending records.

### Checkpoint

- User Test: "Press a q1 trigger early and late, press a second time while the first is pending, and stop transport before pressing. Report actual starts and `get_active_behaviors` waiting records."
- This user evidence differs from unit tests because it verifies Live transport and timing.

## Phase 5: Generic Snap Modifier

### Tangible output

Case-insensitive word-boundary Snap macro detection directly after each Glide target, instant movement, mid-fade completion, and reported Snap state.

### Completion criteria

- No Snap macro preserves all Glide behavior.
- Snap on makes both trigger directions instant.
- Turning Snap on mid-fade jumps to destination.
- Quantize remains pending first, then applies instant at the boundary.
- `CONTROLS` includes Snap and `settings.snap` is reported.

### Context

- Snap detection and state belong to behavior instance records, but the generic modifier mechanism lives in shared services.
- Keep state JSON shape backward compatible for Snap-free instances.

### Dependencies and risks

- Depends on passing Phases 3 and 4.
- Risk: macro `Snap` may be mistaken for a substring or Chain Selector. Use the shared matcher rules and direct-neighbor lookup.
- Recovery: if direct-neighbor ambiguity exists in Live rack parameter order, document and test it with nested racks.

### Steps

- [ ] P5.S1: Extend SetIndex/Glide matching to find an optional macro named `Snap` directly after a Glide target using case-insensitive word-boundary matching.
  - Files: set index or Glide scanner; scanner and Snap tests.
  - Check: step; focused Snap/Snap-free parser tests.
  - Depends: P3.S3.
  - Group: P5S1 (single-agent; no parallel sibling)
  - Tier: standard
- [ ] P5.S2: Add instant Snap handling to Animator/Glide, complete a running fade on Snap-on, and keep pending quantized starts quantized.
  - Files: Glide engine; Animator; Snap tests.
  - Check: step; focused instant/mid-fade/quantize combination tests.
  - Depends: P5.S1, P4.S3.
  - Group: P5S2 (single-agent; no parallel sibling)
  - Tier: deep
- [ ] P5.S3: Add `Snap` to Glide `CONTROLS` and `settings.snap` to instance records; preserve existing records when no Snap macro exists.
  - Files: Glide engine; behavior host/tool tests.
  - Check: phase; `make test`, `.venv/bin/ruff check .`, `LENGTH_CHECK`.
  - Depends: P5.S2.
  - Group: P5S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `.venv/bin/ruff check .`
- `LENGTH_CHECK`
- Snap pure-fake tests plus existing host/tool tests.

### Checkpoint

- User Test: "Toggle Snap while idle and mid-fade, and combine it with q1. Report whether changes are instantaneous and quantization remains pending."

## Phase 6: Idempotent Installer and Manual Steps

### Tangible output

An installer path that is safe and idempotent for repeat runs, with `--yes`/`make install-live` defaults, stale-copy warnings, symlink relinking choices, and final manual steps.

### Completion criteria

- Correct local symlink reports `already linked` and makes no changes.
- Other symlink targets show both paths and offer relink.
- Copied folders offer replacement with symlink as default and mention stale versions.
- Not-installed installs the platform default.
- Non-interactive runs apply defaults.
- Temporary-directory tests cover every case.

### Context

- Primary files: `installer/_remote_script.py`, `install.py`, `Makefile`, `installer/_ui.py`, `tests/installer/`.
- Preserve Windows copy fallback and stale-copy version warning.
- End output lists Control Surface, Live restart, and MCP client configuration.

### Dependencies and risks

- Depends on no behavior phase.
- Risk: destructive relink/copy replacement must be testable and non-interactive. Resolve symlinks before printing and preserve no-change behavior for correct local links.
- Recovery: reject ambiguous paths rather than overwriting and make each branch unit-testable.

### Steps

- [ ] P6.S1: Split `_choose_mode()` into pure case decision functions for correct local symlink, foreign symlink, copied folder, and not-installed cases.
  - Files: `installer/_remote_script.py`; installer tests.
  - Check: step; focused temporary-directory installer tests.
  - Depends: none.
  - Group: P6A
  - Tier: standard
- [ ] P6.S2: Implement relink/copy replacement, stale-copy warnings, `--yes` defaults, and `make install-live`; print remaining manual steps at completion.
  - Files: `installer/_remote_script.py`; `install.py`; `Makefile`; `_ui.py` as needed.
  - Check: step; repeat-run and temporary-directory tests, plus `.venv/bin/ruff check .`.
  - Depends: P6.S1.
  - Group: P6B
  - Tier: standard
- [ ] P6.S3: Run the installer test matrix across correct symlink, foreign symlink, stale copy, fresh copy, and not-installed branches.
  - Files: `tests/installer/` and installer implementation.
  - Check: phase; `make test`, `.venv/bin/ruff check .`, `LENGTH_CHECK`.
  - Depends: P6.S1, P6.S2.
  - Group: P6S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `.venv/bin/ruff check .`
- `LENGTH_CHECK`
- Focused temporary-directory installer tests.

### Checkpoint

- User Test: "Run the installer twice and report the second run's `already linked` output and no Change to the link."

## Phase 7: Documentation, Version, and Final Verification

### Tangible output

Updated behavior and port docs, short installation/test guide, and a version bump for the completed user-visible script release.

### Completion criteria

- `docs/BEHAVIORS.md` describes host-owned services and the thin behavior contract.
- `docs/GLIDE.md` documents quantize syntax and +/-50 ms 0-length boundary accuracy.
- `docs/LOOM_PORT.md` records what loom must port and the new service/feature contracts.
- One user-facing install/test guide contains install, Live setup, MCP config, verification tools, a Glide setup, test checklist, and troubleshooting.
- Version bump is consistent in `ALiveMCP_Remote/__init__.py` and any version-bearing docs or generated data.

### Context

- Use `docs/INSTALLATION.md` as the user-facing guide unless discovery during elaboration identifies a smaller, safer split.
- Update docs only after behavior and installer contracts are stable.
- Run maintainers' manifest/wiki checks if the plan touches MCP definitions or tools.

### Dependencies and risks

- Depends on passing Phases 1-6.
- Risk: documentation claims Live timing that the suite cannot prove. Mark all Live timing observations as user verification items.
- Recovery: do not bump version or declare release complete if final Live test evidence is absent.

### Steps

- [ ] P7.S1: Update `docs/BEHAVIORS.md`, `docs/GLIDE.md`, and `docs/LOOM_PORT.md` for services, quantize syntax, Snap, pending state, and Loom port boundaries.
  - Files: three documentation files.
  - Check: step; prose review plus `python3 maint/verify_docs_tools.py`.
  - Depends: P3.S3, P4.S3, P5.S3.
  - Group: P7S1 (single-agent; no parallel sibling)
  - Tier: standard
- [ ] P7.S2: Extend `docs/INSTALLATION.md` with non-interactive install, Live setup, MCP config, MCP verification tools, Glide setup, test checklist, and troubleshooting.
  - Files: installation docs; no MCP wiki/tool changes.
  - Check: step; links and ordered instruction review.
  - Depends: P6.S3.
  - Group: P7S2 (single-agent; no parallel sibling)
  - Tier: standard
- [ ] P7.S3: Bump `ALiveMCP_Remote/__init__.py` once for the user-visible release and synchronize version-bearing docs or generated output.
  - Files: version constant and directly affected docs/tests.
  - Check: step; version reference search and `make test`.
  - Depends: P7.S1, P7.S2.
  - Group: P7S3 (single-agent; no parallel sibling)
  - Tier: standard
- [ ] P7.S4: Run final repository and documentation validation and preserve Live verification evidence as a persisted user record.
  - Files: no implementation files unless a failed check requires a source fix.
  - Check: final; `make test`, `.venv/bin/ruff check .`, `LENGTH_CHECK`, `python3 maint/verify_docs_tools.py`, `python3 scripts/generate_from_wiki.py --check`.
  - Depends: P7.S3.
  - Group: P7S4 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `.venv/bin/ruff check .`
- `LENGTH_CHECK`
- `python3 maint/verify_docs_tools.py`
- `python3 scripts/generate_from_wiki.py --check`
- `make docs-check` if documentation or MCP manifests change

### Checkpoint

- Final User Verification in Live follows the new guide:
  - Glide remains unchanged without quantize or Snap.
  - `q1` starts on the next bar from early and late presses.
  - Pending start is replaced by a second press.
  - Transport stopped is immediate.
  - `get_active_behaviors` reports `waiting`.
  - Snap on is instant and completes a running fade.
  - A repeat installer run reports `already linked`.

## Progress Log

- 2026-12-16: Canonical plan drafted from the brief and repository current state; future phases intentionally not step-elaborated.
- 2026-12-16: Independent plan review returned not-ready for missing concrete steps and installer `--yes` ambiguity; plan repaired with per-step files, Checks, dependencies, and conservative installer decisions.
- 2026-12-16: Second independent plan review found commit-boundary and Group metadata inconsistencies; repaired by defining one commit per step and adding a Group to every step.
- 2026-12-16: Executor admission review (plan-checker) returned not-ready with E1-E6; execution blocked pending user decisions D1/D2 and plan repairs.
- 2026-12-16: User chose D1=(b) and D2=(a); repaired E1-E6 and W1-W10 (LENGTH_CHECK, venv commands, Phase 1 steps re-elaborated, key/version decisions corrected).
- 2026-12-16: Phase 1 complete (P1.S1 ad92aef, P1.S2 199ee61, P1.S3); awaiting user checkpoint confirmation before Phase 2.
- 2026-12-16: User confirmed Phase 1 checkpoint ("continue"); Phase 2 steps elaborated with Clock/Animator semantics, awaiting approval.
- 2026-12-16: Phase 2 complete (P2.S1 e461016, P2.S2 db65d92, P2.S3); awaiting user checkpoint confirmation before Phase 3.
- 2026-12-16: User confirmed Phase 2 checkpoint ("continue"); Phase 3 steps elaborated with migration design, awaiting approval.
- 2026-12-17: Phase 3 complete (P3.S1 3eca73b, P3.S2 d5ace12, P3.S3); awaiting Live User Test evidence.
