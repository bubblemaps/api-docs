"""Summarize what changed between two OpenAPI specs.

Usage: python diff_openapi.py openapi-old.json openapi.json

Prints the version change, then operations (+ added, - removed, ~ changed) with
their parameter, body, response and deprecation changes, then schemas with
their property, required and enum changes.
"""

import json
import sys


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def same(a, b) -> bool:
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def operations(spec: dict) -> dict[str, dict]:
    ops = {}
    for path, item in spec.get("paths", {}).items():
        for method, op in item.items():
            if isinstance(op, dict) and "responses" in op:
                ops[f"{method.upper()} {path}"] = op
    return ops


def keyed(items: list, key) -> dict:
    return {key(item): item for item in items if isinstance(item, dict)}


def diff_dicts(old: dict, new: dict, label: str, indent: str) -> list[str]:
    lines = []
    for name in sorted(set(old) | set(new), key=str):
        if name not in old:
            lines.append(f"{indent}+ {label} {name}")
        elif name not in new:
            lines.append(f"{indent}- {label} {name}")
        elif not same(old[name], new[name]):
            lines.append(f"{indent}~ {label} {name}")
    return lines


def diff_operation(old: dict, new: dict) -> list[str]:
    lines = []
    if bool(old.get("deprecated")) != bool(new.get("deprecated")):
        lines.append(f"    deprecated: {bool(old.get('deprecated'))} -> {bool(new.get('deprecated'))}")
    if old.get("summary") != new.get("summary"):
        lines.append(f"    summary: {old.get('summary')!r} -> {new.get('summary')!r}")
    if old.get("description") != new.get("description"):
        lines.append(f"    description: {new.get('description')!r}")
    param_key = lambda p: f"{p.get('in')}:{p.get('name')}"
    lines += diff_dicts(
        keyed(old.get("parameters", []), param_key),
        keyed(new.get("parameters", []), param_key),
        "parameter",
        "    ",
    )
    if not same(old.get("requestBody"), new.get("requestBody")):
        lines.append("    ~ requestBody")
    lines += diff_dicts(old.get("responses", {}), new.get("responses", {}), "response", "    ")
    return lines


def diff_schema(old: dict, new: dict) -> list[str]:
    lines = diff_dicts(old.get("properties", {}), new.get("properties", {}), "property", "    ")
    old_req, new_req = set(old.get("required", [])), set(new.get("required", []))
    lines += [f"    + required {name}" for name in sorted(new_req - old_req)]
    lines += [f"    - required {name}" for name in sorted(old_req - new_req)]
    old_enum, new_enum = old.get("enum"), new.get("enum")
    if old_enum is not None or new_enum is not None:
        old_set, new_set = set(old_enum or []), set(new_enum or [])
        lines += [f"    + enum {value}" for value in sorted(new_set - old_set, key=str)]
        lines += [f"    - enum {value}" for value in sorted(old_set - new_set, key=str)]
    if not lines:
        lines.append("    ~ other changes (descriptions, composition, formats...)")
    return lines


def main() -> None:
    old, new = load(sys.argv[1]), load(sys.argv[2])
    print(f"Version: {old.get('info', {}).get('version')} -> {new.get('info', {}).get('version')}")

    print("\n== Operations ==")
    old_ops, new_ops = operations(old), operations(new)
    for key in sorted(set(old_ops) | set(new_ops)):
        op = new_ops.get(key) or old_ops[key]
        flag = " [deprecated]" if op.get("deprecated") else ""
        if key not in old_ops:
            print(f"+ {key}{flag}  ({op.get('summary')})")
        elif key not in new_ops:
            print(f"- {key}  ({op.get('summary')})")
        elif not same(old_ops[key], new_ops[key]):
            print(f"~ {key}{flag}")
            print("\n".join(diff_operation(old_ops[key], new_ops[key])) or "    ~ other changes")

    print("\n== Schemas ==")
    old_schemas = old.get("components", {}).get("schemas", {})
    new_schemas = new.get("components", {}).get("schemas", {})
    for name in sorted(set(old_schemas) | set(new_schemas)):
        if name not in old_schemas:
            print(f"+ {name}")
        elif name not in new_schemas:
            print(f"- {name}")
        elif not same(old_schemas[name], new_schemas[name]):
            print(f"~ {name}")
            print("\n".join(diff_schema(old_schemas[name], new_schemas[name])))


if __name__ == "__main__":
    main()
