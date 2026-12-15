---
status: ready
mode: interactive
canonical_location: planning/behavior-services-plan.md
last_updated: 2026-12-16
current_phase: not started
current_step: not started
next_action: User may approve the plan to begin Phase 1; no implementation starts on plan creation alone.
blockers: none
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
  - New and modified Python files remain no more than 300 lines and Python 3.7-compatible.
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
8. Git inspection requires an explicit Git operation or concrete plan prerequisite. Never stage, commit, branch, push, or run destructive Git commands. Suggest a commit message only if the user later requests one.
9. Each implementation step leaves the applicable suite green and produces one commit. A step commit contains only that step's coherent files and tests; do not combine steps.
10. Phase gate: run the phase's full Validation, compare against Completion criteria, and stop for the interactive checkpoint. No phase boundary starts itself.
11. On phase completion, compact each step to a one-line Check/result record and remove command/outcome duplication from Progress Log.
12. A step or phase is not complete until expected output is persistent and verified.

## Decisions

- Trigger timing: use pure polling for trigger-edge detection. A listener is not justified by the measured tick jitter for this plan: polling already matches the live contract, while a pending quantized start can be replaced correctly at tick edge; exact sub-tick press time would require rescan/listener lifecycle work with no MCP or Set thread crossovers. State this in the code and tests.
- Instance keys: retain track kind/index plus device path and macro index for compatibility, but add a stable rescanning lookup key from rack identity and target/trigger parameter identity where the Live API can expose it. If object identity is unavailable in tests or Live, fall back to the current key. Renames and moves can still remap; the key must not depend on track names.
- Set index interface:
  - `SetIndex.rescan(song) -> dict(pattern, matches)` walks all tracks and rack devices once.
  - Each match is `{"track": {...}, "device": {"name": str, "path": str}, "rack": rack, "trigger": parameter, "target": parameter, "snap": parameter_or_none, "macro_index": int}`.
  - Behaviors register macro-name patterns and own name parsing; the index stores only normalized patterns and returns parameter objects.
- Trigger watcher interface: `TriggerWatcher.register(pattern, owner_key, trigger)`, `tick()` reads values and emits `on`, `off`, or `changed` edge records to the behavior. State is plain `TriggerState`; no Live notifications or Set writes.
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
- Commit/version strategy: add a version bump in the first user-visible behavior or installer milestone, not infrastructure-only internals, and bump once at the final integration milestone after feature behavior is complete. The exact bump is determined from current release conventions during phase elaboration.

## Deferred Items

- Glide v2 Down/Up/Curve knobs and label chains remain out of scope; the shared services must accept them later without changing host ownership or output shape.
- Third-party behavior migration examples are future work; only Glide migrates in this plan.
- Live 11 compatibility verification remains manual unless the available test environment adds it; the plan enforces Python 3.7 syntax but cannot replace Live verification.

## Phase 1: Shared Set and Trigger Infrastructure

### Tangible output

Host-owned Set index and trigger watcher, with plain-fake tests, while Glide continues to run through its existing scanner and engine.

### Completion criteria

- A Set walk is centralized and rescans once on demand or at the 2-second timer.
- Behavior patterns are registered on the Set index and return match records without scanner-specific naming logic.
- Trigger edges are emitted only on value changes and no Live notifications are used.
- Existing behavior tests remain green.

### Context

- Relevant files: `ALiveMCP_Remote/behaviors/host.py`, `behaviors/registry.py`, `behaviors/glide/scanner.py`, and `tests/behaviors/`.
- Preserve `BehaviorHost` isolation: one behavior exception must not stop another.
- The Set index must remain read-only and main-thread-only.

### Dependencies and risks

- Depends on no preceding code.
- Risk: Live rack parameter objects and nested chain collections differ in edge states. Use plain fakes and exception/drop behavior per match.
- Recovery: keep old scanner available until Phase 3 migration is complete.

### Steps

- [ ] P1.S1: Add `ALiveMCP_Remote/behaviors/services/set_index.py` with one all-track/rack walk and pattern registration; migrate nested rack traversal without behavior-specific name parsing.
  - Files: new set-index service; `behaviors/host.py`; `behaviors/registry.py`; behavior tests.
  - Check: step; `pytest -q tests/behaviors/test_behavior_host_and_tools.py tests/behaviors/test_glide_engine.py` and `python3 scripts/check_file_length.py`.
  - Depends: none.
  - Group: P1A
  - Tier: standard
- [ ] P1.S2: Add `ALiveMCP_Remote/behaviors/services/trigger_watcher.py` and host-owned lifecycle, emitting on/off edges only in `tick()`.
  - Files: new trigger-watcher service; host; new pure-fake watcher tests.
  - Check: step; focused trigger-watcher test command plus `python3 scripts/check_file_length.py`.
  - Depends: P1.S1.
  - Group: P1B
  - Tier: standard
- [ ] P1.S3: Keep Glide on the legacy scanner for this phase, add host DI for services, and prove behavior isolation and backward-compatible active records.
  - Files: `behaviors/host.py`; `tests/behaviors/test_behavior_host_and_tools.py`.
  - Check: step; `make test` and `ruff check .`.
  - Depends: P1.S1, P1.S2.
  - Group: P1S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `ruff check .`
- `python3 scripts/check_file_length.py`
- `pytest -q tests/behaviors/test_behavior_host_and_tools.py`

### Checkpoint

- No independent Live user test yet.
- User review: resume to approval for the concrete Phase 1 steps and their commit boundary.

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

### Dependencies and risks

- Depends on Phase 1 service ownership and stable match/key shapes.
- Risk: wall-clock and song-position sources diverge near boundaries. Clock tests use injected values and no Live API assumptions.
- Recovery: retain the existing `_GlideState` until Glide is migrated in Phase 3.

### Steps

- [ ] P2.S1: Create `ALiveMCP_Remote/behaviors/services/clock.py` with an injectable wall clock and derived tempo, signature, transport, beat position, bar length, and beat/bar/fraction boundaries.
  - Files: new clock service; clock tests.
  - Check: step; focused clock tests plus `python3 scripts/check_file_length.py`.
  - Depends: P1.S3.
  - Group: P2S1 (single-agent; no parallel sibling)
  - Tier: standard
- [ ] P2.S2: Create `ALiveMCP_Remote/behaviors/services/animator.py` with key states, reversal, 0-duration completion, disabled-object skips, range clamping, change-only writes, and dead-object drops.
  - Files: new animator service; animator tests.
  - Check: step; focused animator tests plus `ruff check .`.
  - Depends: P2.S1.
  - Group: P2S2 (single-agent; no parallel sibling)
  - Tier: deep
- [ ] P2.S3: Add service construction to `BehaviorHost`, inject plain fakes in tests, and run a full phase gate.
  - Files: `behaviors/host.py`; behavior test helpers.
  - Check: phase; `make test`, `ruff check .`, `python3 scripts/check_file_length.py`.
  - Depends: P2.S1, P2.S2.
  - Group: P2S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `ruff check .`
- `python3 scripts/check_file_length.py`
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

### Steps

- [ ] P3.S1: Move Glide name parsing and instance declaration into thin behavior code; register macro patterns on SetIndex and stop engine-owned Set walking.
  - Files: `behaviors/glide/scanner.py`; `behaviors/glide/engine.py`; behavior registry/tests.
  - Check: step; existing Glide scanner tests plus `python3 scripts/check_file_length.py`.
  - Depends: P2.S3.
  - Group: P3S1 (single-agent; no parallel sibling)
  - Tier: standard
- [ ] P3.S2: Replace `_GlideState` ramp writes with Animator calls while preserving idle follow, reversal, 0-bars, and 2-second rescan timing.
  - Files: `behaviors/glide/engine.py`; `tests/behaviors/test_glide_engine.py`.
  - Check: step; `pytest -q tests/behaviors/test_glide_engine.py`.
  - Depends: P3.S1.
  - Group: P3S2 (single-agent; no parallel sibling)
  - Tier: deep
- [ ] P3.S3: Preserve existing instance JSON and add backward-compatibility assertions for state, settings, track, device, target, and position.
  - Files: engine and behavior host/tool tests.
  - Check: phase; `make test`, `ruff check .`, `python3 scripts/check_file_length.py`.
  - Depends: P3.S1, P3.S2.
  - Group: P3S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `ruff check .`
- `python3 scripts/check_file_length.py`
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
  - Check: phase; `make test`, `ruff check .`, `python3 scripts/check_file_length.py`.
  - Depends: P4.S2.
  - Group: P4S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `ruff check .`
- `python3 scripts/check_file_length.py`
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
  - Check: phase; `make test`, `ruff check .`, `python3 scripts/check_file_length.py`.
  - Depends: P5.S2.
  - Group: P5S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `ruff check .`
- `python3 scripts/check_file_length.py`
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
  - Check: step; repeat-run and temporary-directory tests, plus `ruff check .`.
  - Depends: P6.S1.
  - Group: P6B
  - Tier: standard
- [ ] P6.S3: Run the installer test matrix across correct symlink, foreign symlink, stale copy, fresh copy, and not-installed branches.
  - Files: `tests/installer/` and installer implementation.
  - Check: phase; `make test`, `ruff check .`, `python3 scripts/check_file_length.py`.
  - Depends: P6.S1, P6.S2.
  - Group: P6S3 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `ruff check .`
- `python3 scripts/check_file_length.py`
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
  - Check: final; `make test`, `ruff check .`, `python3 scripts/check_file_length.py`, `python3 maint/verify_docs_tools.py`, `python3 scripts/generate_from_wiki.py --check`.
  - Depends: P7.S3.
  - Group: P7S4 (single-agent; no parallel sibling)
  - Tier: standard

### Validation

- `make test`
- `ruff check .`
- `python3 scripts/check_file_length.py`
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
