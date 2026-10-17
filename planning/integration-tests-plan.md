# Integration Test Plan

**Goal:** One test per write tool that can be verified by a read. Tests run against a live Ableton session over the TCP socket — no mocking, no file saving.

---

## Constraints

- Transport: call `ableton_client._call_ableton` directly (not MCP protocol layer — that's already unit-tested)
- Skip entire suite if Ableton unreachable (no connection = skip, not fail)
- Every test restores pre-test state in teardown (yield fixtures)
- Mark all tests `@pytest.mark.integration` — excluded from default `make test` run, invoked with `pytest -m integration`
- Assume Live set has: ≥1 MIDI track at index 0 with ≥1 empty clip slot, ≥1 scene, ≥1 return track

---

## Directory Layout

```text
tests/integration/
├── conftest.py          # live fixture, _call helper, skip-if-offline logic
├── test_session.py      # tempo, loop, time sig, metronome, overdub, record modes
├── test_transport.py    # punch in/out, arrangement overdub, loop enabled
├── test_tracks.py       # create/rename/vol/pan/arm/solo/mute/color/annotation/delay/send
├── test_clips.py        # create clip, name/loop/mute/gain/pitch/color/annotation/start_time
├── test_midi_notes.py   # add/remove/replace/get notes, select/deselect
├── test_scenes.py       # create/rename/color/delete scene
├── test_devices.py      # add device, param set, on-off toggle, delete device
├── test_mixing.py       # master vol/pan, groove amount, return track volume, crossfader
└── test_locators.py     # create/delete locator, get_locators round-trip
```

---

## conftest.py Design

```python
import pytest
from ableton_client import _call_ableton

def _call(action, **params):
    return _call_ableton(action, params)

@pytest.fixture(scope="session", autouse=True)
def require_live():
    """Skip entire integration suite if Ableton is not reachable."""
    r = _call("ping")
    if not r.get("ok"):
        pytest.skip("Ableton not reachable — skipping integration suite")

@pytest.fixture
def call():
    return _call
```

`_call` is a thin alias used in every test — keeps tests readable.

---

## Test Files and Coverage

### test_session.py

| Test | Write | Read | Restore |
| --- | --- | --- | --- |
| `test_set_tempo` | `set_tempo(bpm=120)` | `get_session_info().bpm == 120` | restore original bpm |
| `test_set_time_signature` | `set_time_signature(3, 4)` | `get_signature_numerator/denominator` | restore |
| `test_set_loop_start` | `set_loop_start(bars=2)` | `get_session_info().loop_start` | restore |
| `test_set_loop_length` | `set_loop_length(bars=4)` | `get_session_info().loop_length` | restore |
| `test_set_metronome` | `set_metronome(True)` | `get_session_info().metronome` | restore |
| `test_set_metronome_volume` | `set_metronome_volume(0.5)` | `get_metronome_volume()` | restore |
| `test_set_session_record` | `set_session_record(True)` | `get_session_record()` | restore |
| `test_set_session_automation_record` | `set_session_automation_record(True)` | `get_session_automation_record()` | restore |
| `test_set_arrangement_overdub` | `set_arrangement_overdub(True)` | `get_arrangement_overdub()` | restore |
| `test_set_loop_enabled` | `set_loop_enabled(True)` | `get_loop_enabled()` | restore |
| `test_set_record_mode` | `set_record_mode(1)` | no direct read — assert `ok: true` only | N/A |

### test_tracks.py

| Test | Write | Read | Restore |
| --- | --- | --- | --- |
| `test_create_and_delete_midi_track` | `create_midi_track` | `get_track_info(new_idx)` → has name | `delete_track(new_idx)` |
| `test_create_and_delete_audio_track` | `create_audio_track` | `get_track_info(new_idx)` | `delete_track(new_idx)` |
| `test_rename_track` | `rename_track(0, "IntegTest")` | `get_track_info(0).name == "IntegTest"` | restore original name |
| `test_set_track_volume` | `set_track_volume(0, 0.5)` | `get_track_info(0).volume == 0.5` | restore |
| `test_set_track_pan` | `set_track_pan(0, 0.25)` | `get_track_info(0).pan == 0.25` | restore |
| `test_arm_track` | `arm_track(0, True)` | `get_track_info(0).arm == True` | restore |
| `test_solo_track` | `solo_track(0, True)` | `get_track_info(0).solo == True` | restore |
| `test_mute_track` | `mute_track(0, True)` | `get_track_info(0).mute == True` | restore |
| `test_set_track_color` | `set_track_color(0, 0xFF0000)` | `get_track_color(0)` | restore |
| `test_set_track_annotation` | `set_track_annotation(0, "test")` | `get_track_annotation(0)` | restore |
| `test_set_track_delay` | `set_track_delay(0, 10)` | `get_track_delay(0)` | restore |
| `test_set_track_send` | `set_track_send(0, 0, 0.75)` | `get_track_sends(0)[0]` | restore |
| `test_duplicate_track` | `duplicate_track(0)` | track count increases | `delete_track(new_idx)` |
| `test_set_track_annotation` | `set_track_annotation(0, "x")` | `get_track_annotation(0)` | restore |

### test_clips.py

Fixture: create a fresh MIDI clip on track 0 slot 0 before each test, delete after.

| Test | Write | Read | Restore |
| --- | --- | --- | --- |
| `test_create_midi_clip` | `create_midi_clip(0, 0, 4)` | `get_clip_info(0, 0).length == 4` | `delete_clip` |
| `test_set_clip_name` | `set_clip_name(0, 0, "MyClip")` | `get_clip_info(0, 0).name` | restore |
| `test_set_clip_looping` | `set_clip_looping(0, 0, True)` | `get_clip_info(0, 0).looping` | restore |
| `test_set_clip_loop_start` | `set_clip_loop_start(0, 0, 1.0)` | `get_clip_info(0, 0).loop_start` | restore |
| `test_set_clip_loop_end` | `set_clip_loop_end(0, 0, 3.0)` | `get_clip_info(0, 0).loop_end` | restore |
| `test_set_clip_start_marker` | `set_clip_start_marker(0, 0, 0.5)` | `get_clip_info(0, 0).start_marker` | restore |
| `test_set_clip_end_marker` | `set_clip_end_marker(0, 0, 3.5)` | `get_clip_info(0, 0).end_marker` | restore |
| `test_set_clip_muted` | `set_clip_muted(0, 0, True)` | `get_clip_info(0, 0).muted` | restore |
| `test_set_clip_gain` | `set_clip_gain(0, 0, 0.7)` | `get_clip_info(0, 0).gain` | restore |
| `test_set_clip_pitch_coarse` | `set_clip_pitch_coarse(0, 0, 3)` | `get_clip_info(0, 0).pitch_coarse` | restore |
| `test_set_clip_pitch_fine` | `set_clip_pitch_fine(0, 0, 15)` | `get_clip_info(0, 0).pitch_fine` | restore |
| `test_set_clip_color` | `set_clip_color(0, 0, 0x00FF00)` | `get_clip_color(0, 0)` | restore |
| `test_set_clip_annotation` | `set_clip_annotation(0, 0, "note")` | `get_clip_annotation(0, 0)` | restore |
| `test_set_clip_start_time` | `set_clip_start_time(0, 0, 2.0)` | `get_clip_start_time(0, 0)` | restore |

### test_midi_notes.py

Fixture: create MIDI clip, ensure empty.

| Test | Write | Read | Restore |
| --- | --- | --- | --- |
| `test_add_and_get_notes` | `add_notes(0, 0, [{pitch:60, time:0, duration:1, velocity:100}])` | `get_clip_notes(0, 0)` has 1 note | `remove_notes` |
| `test_remove_notes` | add note then `remove_notes(0, 0, 0, 1)` | `get_clip_notes` empty | — |
| `test_replace_selected_notes` | add note, select, `replace_selected_notes(...)` | `get_notes_extended` reflects new pitch | cleanup |

### test_scenes.py

| Test | Write | Read | Restore |
| --- | --- | --- | --- |
| `test_create_and_delete_scene` | `create_scene(idx)` | `get_scene_info(idx)` | `delete_scene` |
| `test_rename_scene` | `rename_scene(0, "IntegScene")` | `get_scene_info(0).name` | restore |
| `test_set_scene_color` | `set_scene_color(0, 0x0000FF)` | `get_scene_color(0)` | restore |
| `test_duplicate_scene` | `duplicate_scene(0)` | scene count +1 | `delete_scene` |

### test_devices.py

Requires at least one device loadable by name (e.g. "Reverb" built-in). Use `browse_devices` first to pick a safe device name.

| Test | Write | Read | Restore |
| --- | --- | --- | --- |
| `test_add_and_delete_device` | `add_device(0, "Reverb")` | `get_track_devices(0)` count +1 | `delete_device` |
| `test_set_device_param` | `set_device_param(0, 0, 0, 0.5)` | `get_device_parameters(0, 0)[0].value` | restore |
| `test_set_device_on_off` | `set_device_on_off(0, 0, False)` | `get_device_parameters(0, 0)` on state | restore |
| `test_set_device_parameter_by_name` | `set_device_parameter_by_name(0, 0, "Decay Time", 2.0)` | `get_device_parameter_by_name(...)` | restore |

### test_mixing.py

| Test | Write | Read | Restore |
| --- | --- | --- | --- |
| `test_set_master_volume` | `set_master_volume(0.8)` | `get_master_track_info().volume` | restore |
| `test_set_master_pan` | `set_master_pan(0.1)` | `get_master_track_info().pan` | restore |
| `test_set_groove_amount` | `set_groove_amount(0.5)` | `get_groove_amount()` | restore |
| `test_set_return_track_volume` | `set_return_track_volume(0, 0.6)` | `get_return_track_info(0).volume` | restore |
| `test_set_crossfader_assignment` | `set_crossfader_assignment(0, "A")` | `get_crossfader_assignment(0)` | restore |

### test_locators.py

| Test | Write | Read | Restore |
| --- | --- | --- | --- |
| `test_create_and_delete_locator` | `create_locator(time=4.0, name="Test")` | `get_locators()` contains it | `delete_locator` |

---

## Tools Excluded (write-only / no readable state)

| Tool | Reason |
| --- | --- |
| `start_playback / stop_playback / continue_playing` | Transport state — test separately or via `get_current_time` drift |
| `start_recording / stop_recording` | Requires armed track + audio interface |
| `trigger_session_record` | Complex state |
| `tap_tempo` | One-shot, no deterministic read |
| `undo / redo` | Side-effects unpredictable in integration context |
| `re_enable_automation` | No direct read |
| `set_back_to_arranger` | UI state only |
| `capture_midi` | Requires playing MIDI |
| `nudge_up / nudge_down` | No deterministic read |
| `launch_clip / stop_clip / launch_scene` | Session state — integration later |
| `freeze_track / unfreeze_track / flatten_track` | Expensive, modifies audio |
| `show_plugin_window / hide_plugin_window` | UI only |
| `show_arrangement_view / show_clip_view / focus_track / scroll_view_to_time` | UI only |
| `send_midi_cc / send_program_change` | Fire-and-forget, no read |
| `show_message_box` | UI only |
| `jump_to_time / jump_to_next_cue / jump_to_prev_cue / jump_by_amount` | Transport, verify via `get_current_time` if needed |
| `quantize_clip / quantize_clip_pitch` | Destructive to clip, complex to verify |
| `set_clip_signature_numerator` | Verify via `get_clip_info` — add if field exposed |
| `randomize_device / randomize_device_parameters` | Non-deterministic |
| `duplicate_to_arrangement / consolidate_clip` | Arrangement ops, complex state |
| `create_take_lane / delete_take_lane` | Live 12 only |
| `set_clip_groove / set_clip_groove_amount` | Verify via `get_clip_info` — add if exposed |
| `set_sample_playback_mode` | Requires Simpler on track |
| `set_clip_warp_mode / set_clip_warping / set_clip_ram_mode` | Requires audio clip |
| `group_tracks / ungroup_track / create_group_track` | Add after basic track tests stable |
| `set_chain_mute / set_chain_solo` | Requires Rack device |
| `insert_automation_step / remove_automation_step` | Add after envelope tests stable |
| `create_audio_clip_in_lane / create_midi_clip_in_lane` | Live 12 + take lanes |

---

## Pytest Marker Config

Add to `pyproject.toml`:

```toml
[tool.pytest.ini_options]
markers = [
    "integration: requires live Ableton session on 127.0.0.1:9004",
]
```

Run integration tests:

```bash
pytest -m integration tests/integration/
```

Run unit tests only (default):

```bash
pytest -m "not integration"
```

---

## Implementation Order

1. `tests/integration/conftest.py` — `require_live` + `call` fixtures
2. `test_session.py` — easiest, no track/clip state needed
3. `test_tracks.py` — build track fixture pattern used by clips/devices
4. `test_clips.py` — depends on track fixture
5. `test_midi_notes.py` — depends on clip fixture
6. `test_scenes.py` — independent
7. `test_devices.py` — requires knowing a loadable device name
8. `test_mixing.py` — independent
9. `test_locators.py` — independent

---

## Open Questions

1. **Device name for `add_device`**: `browse_devices` output varies by Ableton version/suite. Plan: in `test_devices.py` conftest, call `browse_devices("audio_effects")` first and pick first result name dynamically.
2. **Slot assumption**: tests assume track 0, slot 0 is empty. If Live set has clips there, clip tests will fail. Consider a dedicated "integration" track created at session start and torn down at session end.
3. **Return track existence**: `test_mixing.py` needs at least 1 return track. Skip if `get_return_track_count() == 0`.
4. **Parallel safety**: tests must run serially (`pytest -p no:randomly` or `--dist no`) — shared Live state is not thread-safe.
