#!/usr/bin/env python3
"""Keep the MCP tool definitions in mcp_tool_defs/ in sync with the tool registry.

Registry tools without a definition get one generated from their wiki page
(description and parameters). Definitions for tools no longer in the registry
are dropped. Existing definitions are never rewritten, so hand-tuned
descriptions and schemas survive.

Usage:
  python3 scripts/generate_from_wiki.py --check   # exit 1 if definitions would change
  python3 scripts/generate_from_wiki.py --apply   # write mcp_tool_defs/ parts, index and full.json
"""

import argparse
import ast
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "ALiveMCP_Remote", "tools", "core", "registry.py")
WIKI_ROOT = os.path.join(ROOT, "docs", "wiki", "tools")
CHUNK_SIZE = 200

_PARAM_RE = re.compile(r"^-\s+`(\w+)`\s*\(([^)]*)\)\s*(?:[:—–-]\s*(.*))?$")
_TYPES = {
    "int": "integer",
    "integer": "integer",
    "float": "number",
    "number": "number",
    "str": "string",
    "string": "string",
    "bool": "boolean",
    "boolean": "boolean",
    "list": "array",
    "array": "array",
    "dict": "object",
    "object": "object",
}


def load_available_tools(registry_path=REGISTRY):
    """AVAILABLE_TOOLS from the registry, read without importing it."""
    tree = ast.parse(open(registry_path, encoding="utf-8").read(), registry_path)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "AVAILABLE_TOOLS":
                    return list(ast.literal_eval(node.value))
    return []


def collect_wiki_pages(wiki_root=WIKI_ROOT):
    """Map tool name -> wiki page text for every page under docs/wiki/tools."""
    pages = {}
    for root, _, files in os.walk(wiki_root):
        for fn in files:
            if fn.endswith(".md"):
                with open(os.path.join(root, fn), encoding="utf-8") as f:
                    pages[os.path.splitext(fn)[0]] = f.read()
    return pages


def _split_frontmatter(text):
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    meta = {}
    for line in parts[1].splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip("\"'")
    return meta, parts[2]


def parse_description(text):
    """Frontmatter summary, else a **Summary:** line, else the first prose line after the title."""
    meta, body = _split_frontmatter(text)
    if meta.get("summary"):
        return meta["summary"]
    lines = [line.strip() for line in body.splitlines()]
    for line in lines:
        if line.startswith("**Summary:**"):
            return line[len("**Summary:**") :].strip()
    prose = [
        line
        for line in lines
        if line and not line.startswith(("#", "**", "-", "`", "{", "Parameters", "Returns"))
    ]
    if len(prose) >= 2:
        return prose[1]  # prose[0] is the short title line under the heading
    return prose[0] if prose else ""


def parse_parameters(text):
    """JSON schema from the bullet list under the Parameters heading."""
    _, body = _split_frontmatter(text)
    properties, required, in_params = {}, [], False
    for raw in body.splitlines():
        line = raw.strip()
        if line.lstrip("*").startswith("Parameters"):
            in_params = "none" not in line.lower()
            continue
        if not in_params:
            continue
        if not line:
            continue
        match = _PARAM_RE.match(line)
        if not match:
            if not line.startswith("-"):
                in_params = False
            continue
        name, type_text, desc = match.group(1), match.group(2).lower(), match.group(3) or ""
        base = type_text.split(",")[0].strip()
        prop = {"type": _TYPES.get(base, "string")}
        if desc:
            prop["description"] = desc.strip()
        properties[name] = prop
        if "optional" not in type_text:
            required.append(name)
    schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    return schema


def definition_from_wiki(name, text):
    """[name, description, schema] built from one wiki page."""
    return [name, parse_description(text) or name, parse_parameters(text)]


def load_defs(defs_dir):
    """Current definitions, in part order."""
    with open(os.path.join(defs_dir, "index.json"), encoding="utf-8") as f:
        index = json.load(f)
    defs = []
    for part in index.get("parts", []):
        with open(os.path.join(defs_dir, part), encoding="utf-8") as f:
            defs.extend(json.load(f))
    return defs


def sync_defs(current, available, pages):
    """Drop definitions not in the registry; add wiki-generated ones for missing tools."""
    registry = set(available)
    kept = [d for d in current if d[0] in registry]
    have = {d[0] for d in kept}
    missing = [name for name in available if name not in have]
    unresolved = [name for name in missing if name not in pages]
    added = [definition_from_wiki(name, pages[name]) for name in missing if name in pages]
    return kept + added, missing, unresolved


def write_defs(defs_dir, defs):
    """Write parts, index.json and full.json in the runtime tool-definition format."""
    parts = []
    for i in range(0, len(defs), CHUNK_SIZE):
        name = f"part_{i // CHUNK_SIZE:03d}.json"
        with open(os.path.join(defs_dir, name), "w", encoding="utf-8") as f:
            f.write(json.dumps(defs[i : i + CHUNK_SIZE], indent=2, ensure_ascii=False) + "\n")
        parts.append(name)
    with open(os.path.join(defs_dir, "index.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"parts": parts, "count": len(defs)}, indent=2) + "\n")
    with open(os.path.join(defs_dir, "full.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(defs, indent=2) + "\n")


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=os.path.join(ROOT, "mcp_tool_defs"))
    parser.add_argument(
        "--manifest", help="Ignored; the manifest is owned by generate_tool_manifest.py"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Exit 1 if definitions would change")
    mode.add_argument("--apply", action="store_true", help="Write updated definitions")
    args = parser.parse_args(argv)

    current = load_defs(args.output_dir)
    synced, missing, unresolved = sync_defs(current, load_available_tools(), collect_wiki_pages())
    removed = sorted({d[0] for d in current} - {d[0] for d in synced})
    for name in unresolved:
        print(f"No wiki page to generate a definition from: {name}", file=sys.stderr)
    for name in missing:
        if name not in unresolved:
            print(f"Missing definition, generated from wiki: {name}")
    for name in removed:
        print(f"Definition for unregistered tool removed: {name}")

    changed = synced != current
    if args.apply:
        if changed:
            write_defs(args.output_dir, synced)
        print(f"MCP tool definitions: {len(synced)} ({'updated' if changed else 'unchanged'})")
        return 1 if unresolved else 0
    if changed or unresolved:
        print("MCP tool definitions are out of sync; run with --apply", file=sys.stderr)
        return 1
    print(f"MCP tool definitions in sync ({len(synced)} tools)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
