# Brief: plan MCP tool and tooling fixes

You are writing an **implementation plan**, not code. Another agent implements it. Produce `planning/mcp-fixes-plan.md`. This work is independent of `planning/behavior-services.instructions.md` and can land before or after it.

Read `CLAUDE.md` first (constraints, how to add or change tools, tool-definition sync).

## 1. Parameter display text is a raw number

`DeviceParameter.display_value` is a **float** in Live 12.4.17 (confirmed by runtime introspection), not the text Live shows. Tools that return `str(param.display_value)` give `"10558.0"` where Live shows `10.6 s`. The readable text is `param.str_for_value(param.value)`; `get_rack_contents` already uses it and returns `"132 Hz"`.

Affected (search for `.display_value`):

- `tools/devices/devices_display.py`: `get_device_param_display_value`, `get_all_param_display_values`
- `tools/devices/devices_extras.py`
- `tools/tracks/tracks_devices.py`
- `tools/mixing/mixing_master_devices.py`

Fix: one shared helper (e.g. in `tools/core/`) that returns the formatted text, used everywhere. Keep the raw value in the response as `raw_value` where it is already returned. Update wiki pages whose examples show the wrong form.

## 2. Reading `value_items` crashes on non-switch parameters

`value_items` raises a runtime error when `is_quantized` is false. `hasattr(param, "value_items")` does not catch that (it only catches `AttributeError`), so `get_all_param_display_values` fails for any device with a continuous parameter: observed on Drift with "Only quantized parameters have value items".

Affected: `devices_display.py`, `devices_extras.py`, `mixing_master_devices.py` (the `hasattr(param, "value_items")` pattern). `tracks_devices.py` and `devices_rack_contents.py` already check `is_quantized`.

Fix: a shared helper that returns `value_items` only when `is_quantized`, else `[]`.

## 3. Tests that mirror Live

Existing mocks let `value_items` and `display_value` return anything. Add a fake parameter class whose `value_items` raises when not quantized and whose `display_value` is a float, and cover every affected tool with it.

## 4. Tooling portability and lint debt

- `Makefile` `lint-md` still runs `npx --prefix ../Music`; apply the same fallback the pre-commit hook now uses (plain `npx` when `../Music` is absent).
- `ruff format --check .` reports 8 Markdown files (Python code blocks inside docs). Decide: format them, or exclude Markdown in the ruff config. Either way `ruff format --check .` must pass.
- Many tool docstrings still contain `TODO: describe parameters/return value`. Scope a pass for the custom tools and the tools touched above; leave the rest unless trivial.

## 5. LOM knowledge (lom-schema repo, separate commits)

Record first-hand findings as verification records on existing facts, following that repo's public-boundary rules:

- `DeviceParameter.display_value` is a float (runtime introspection; already recorded as read-write) and is not the GUI text; `str_for_value` gives the text.
- `DeviceParameter.value_items` raises when `is_quantized` is false (observed through a tool error on Live 12.4.17).

## Plan contents

- Ordered steps, each one commit with the test suite green; checks per step (`make test`, `ruff check .`, `ruff format --check .`, `scripts/check_file_length.py`, `maint/verify_docs_tools.py`, `scripts/generate_from_wiki.py --check`).
- Version bump for Remote Script changes.
- A user verification step in Live: `get_all_param_display_values` on a Drift device returns formatted values (e.g. release in seconds); `get_device_param_display_value` matches what Live shows; master-device tools return text, not numbers.

## Not in scope

Behavior services, quantize, Snap, installer and install guide (covered by `planning/behavior-services.instructions.md`).
