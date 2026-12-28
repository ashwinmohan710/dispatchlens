"""Compares two versions of a contract and flags changes that break producers or consumers.

    python -m dispatchlens.compat old.schema.json new.schema.json

Exits with status 1 when a change is breaking, so a pull request check can block the merge.
"""

import json
import sys
from pathlib import Path

LIMITS = ("minimum", "exclusiveMinimum", "maximum", "exclusiveMaximum", "minLength", "maxLength")


def compare(old: dict, new: dict) -> list[dict]:
    changes: list[dict] = []

    def add(breaking: bool, field: str, message: str) -> None:
        changes.append({"breaking": breaking, "field": field, "message": message})

    before, after = old.get("properties", {}), new.get("properties", {})
    was_required, is_required = set(old.get("required", [])), set(new.get("required", []))

    for name in sorted(set(before) - set(after)):
        add(True, name, "field was removed")
    for name in sorted(set(after) - set(before)):
        required = name in is_required
        add(required, name, "new required field" if required else "new optional field")
    for name in sorted(set(before) & set(after)):
        a, b = before[name], after[name]
        if name in is_required and name not in was_required:
            add(True, name, "is now required")
        if name in was_required and name not in is_required:
            add(True, name, "is no longer guaranteed to be present")
        if a.get("type") != b.get("type"):
            add(True, name, f"type changed from {a.get('type')} to {b.get('type')}")
        for key in ("pattern", "format"):
            if a.get(key) != b.get(key):
                add(b.get(key) is not None, name, f"{key} changed")
        if a.get("enum") != b.get("enum"):
            was, now = set(map(str, a.get("enum", []))), set(map(str, b.get("enum", [])))
            if was - now:
                add(True, name, f"values no longer allowed: {', '.join(sorted(was - now))}")
            if now - was:
                add(
                    True, name, f"new values consumers may not know: {', '.join(sorted(now - was))}"
                )
        for key in LIMITS:
            if a.get(key) != b.get(key):
                add(
                    b.get(key) is not None, name, f"{key} changed from {a.get(key)} to {b.get(key)}"
                )
    if old.get("additionalProperties", True) and not new.get("additionalProperties", True):
        add(True, "", "unknown fields are now rejected")
    return changes


def main(argv: list[str] | None = None) -> int:
    paths = sys.argv[1:] if argv is None else argv
    if len(paths) != 2:
        print("usage: python -m dispatchlens.compat OLD NEW", file=sys.stderr)
        return 2
    old, new = (json.loads(Path(p).read_text()) for p in paths)
    changes = compare(old, new)
    for change in changes:
        label = "BREAKING" if change["breaking"] else "ok"
        print(f"{label:9} {change['field'] or '(contract)'}: {change['message']}")
    if not changes:
        print("No contract changes")
    return int(any(c["breaking"] for c in changes))


if __name__ == "__main__":
    sys.exit(main())
