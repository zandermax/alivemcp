"""Tests for the MCP tool-definition sync script (scripts/generate_from_wiki.py)."""

import json

from scripts import generate_from_wiki as gen

PAGE_A = """---
name: "do_thing"
summary: ""
---

# do_thing

Do Thing

Does the thing to a track.

Parameters:

- `track_index` (integer): 0-based track index
- `level` (float, optional): amount

Returns:

- `ok`: boolean
"""

PAGE_B = """---
name: "other"
summary: "Other summary."
---

# other

**Parameters:**

- `name` (str) — the name
"""


def test_parse_description_prefers_summary_then_prose():
    assert gen.parse_description(PAGE_B) == "Other summary."
    assert gen.parse_description(PAGE_A) == "Does the thing to a track."


def test_parse_parameters_types_and_required():
    schema = gen.parse_parameters(PAGE_A)
    assert schema["properties"]["track_index"] == {
        "type": "integer",
        "description": "0-based track index",
    }
    assert schema["properties"]["level"]["type"] == "number"
    assert schema["required"] == ["track_index"]
    assert gen.parse_parameters(PAGE_B)["properties"]["name"]["type"] == "string"


def test_parameters_none():
    assert gen.parse_parameters("# x\n\nParameters: None\n") == {
        "type": "object",
        "properties": {},
    }


def test_sync_keeps_existing_adds_missing_drops_removed():
    current = [["keep", "hand written", {"type": "object", "properties": {}}], ["gone", "d", {}]]
    synced, missing, unresolved = gen.sync_defs(
        current, ["keep", "do_thing", "nowiki"], {"do_thing": PAGE_A}
    )
    assert synced[0] == current[0]
    assert [d[0] for d in synced] == ["keep", "do_thing"]
    assert missing == ["do_thing", "nowiki"]
    assert unresolved == ["nowiki"]


def test_write_and_load_roundtrip(tmp_path):
    defs = [[f"t{i}", "d", {"type": "object", "properties": {}}] for i in range(205)]
    gen.write_defs(str(tmp_path), defs)
    index = json.loads((tmp_path / "index.json").read_text())
    assert index == {"parts": ["part_000.json", "part_001.json"], "count": 205}
    assert gen.load_defs(str(tmp_path)) == defs
    assert json.loads((tmp_path / "full.json").read_text()) == defs


def test_repository_definitions_are_in_sync():
    current = gen.load_defs(gen.os.path.join(gen.ROOT, "mcp_tool_defs"))
    synced, _, unresolved = gen.sync_defs(
        current, gen.load_available_tools(), gen.collect_wiki_pages()
    )
    assert synced == current
    assert unresolved == []
