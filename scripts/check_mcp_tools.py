"""Offline WebOS v1 naming examples. No dispatch, logging or external dependencies."""
import argparse
import json
from pathlib import Path
import re


def qualified(app, name):
    """Portable profile for providers with a 64-character function name limit."""
    if not isinstance(app, str) or not re.fullmatch(r"[a-z][a-z0-9]*(?:[-_][a-z0-9]+)*", app):
        raise ValueError("invalid app id")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*", name):
        raise ValueError("invalid local tool name")
    key = f"mcp__{app}__{name}"
    if len(key) > 64:
        raise ValueError("name exceeds portable transport limit")
    return key


def catalog(groups):
    """Check a synthetic request containing only app namespaces, never grants."""
    pairs, seen = {}, set()
    if not isinstance(groups, list) or not groups:
        raise ValueError("expected a nonempty list of app namespaces")
    for group in groups:
        if not isinstance(group, dict) or group.get("type") != "namespace":
            raise ValueError("expected grouped tools")
        ns, tools = group.get("name"), group.get("tools")
        if not isinstance(ns, str) or not ns.startswith("mcp__") or ns in seen:
            raise ValueError("missing or duplicate MCP namespace")
        seen.add(ns)
        if not isinstance(tools, list) or not tools:
            raise ValueError("expected app functions")
        for fn in tools:
            if not isinstance(fn, dict) or fn.get("type") != "function" or "namespace" in fn:
                raise ValueError("expected a local function")
            params = fn.get("parameters")
            if not isinstance(params, dict) or params.get("type") != "object":
                raise ValueError("expected an object schema")
            key = qualified(ns[5:], fn.get("name"))
            if key in pairs:
                raise ValueError("duplicate tool")
            pairs[key] = (ns, fn["name"])
    return pairs


def counts(pairs, receipts):
    """Count effects and attempts in one synthetic scope, ignoring redelivery."""
    events, operations, executed, succeeded = {}, {}, set(), set()
    for op, key, phase, attempt, outcome in receipts:
        if key not in pairs or operations.setdefault(op, key) != key:
            raise ValueError("unknown or mismatched operation")
        event = (op, phase, attempt)
        if events.setdefault(event, outcome) != outcome:
            raise ValueError("conflicting receipt")
        if phase == "execution":
            executed.add(op)
            if outcome == "succeeded":
                succeeded.add(op)
    return len(events), len(executed), len(succeeded)


def check_examples():
    def group(app, name):
        fn = dict(type="function", name=name, parameters={"type": "object"})
        return dict(type="namespace", name="mcp__" + app, tools=[fn])

    def reject(func, *args):
        try:
            func(*args)
        except ValueError:
            return
        raise AssertionError("invalid example accepted")

    rows = [("weather", "forecast"), ("wordcraft", "save_document"),
            ("gridcraft", "save_workbook"), ("solidcraft", "save")]
    guide = (Path(__file__).resolve().parents[1] / "docs/mcp-tools.md").read_text()
    groups = [group(*row) for row in rows]
    pairs = catalog(groups + [group("demo-app", "save")])
    for app, tool in rows:
        key = qualified(app, tool)
        if f"`{key}`" not in guide or pairs[key] != ("mcp__" + app, tool):
            raise AssertionError("guide or name round trip changed")
    for app, tool in [("", "save"), ("App", "save"), ("x__y", "save"), ("x", "a__b"),
                      ("x", "_save"), ("x", "save."), ("x", "a" * 57)]:
        reject(qualified, app, tool)
    if len(qualified("x", "a" * 56)) != 64:
        raise AssertionError("boundary length")
    first = groups[0]
    reject(catalog, [first, first])
    reject(catalog, [dict(first, tools=first["tools"] * 2)])
    reject(catalog, [dict(first, tools=[first])])
    reject(catalog, [dict(type="function", name="mcp__weather__forecast")])
    key = qualified("weather", "forecast")
    event = ("a", key, "execution", 1, "succeeded")
    sample = [event, event, ("a", key, "delivery", 1, "failed"),
              ("a", key, "delivery", 2, "succeeded"), ("b", key, "execution", 1, "unknown"),
              ("c", key, "selection", 1, "denied")]
    if counts(pairs, sample) != (5, 2, 1):
        raise AssertionError("duplicate, retry or unknown effect miscounted")
    reject(counts, pairs, [event, ("a", key, "execution", 1, "failed")])
    reject(counts, pairs, [event, ("a", "mcp__demo-app__save", "delivery", 1, "succeeded")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", nargs="?", type=Path, help="synthetic app-only request JSON")
    args = parser.parse_args()
    check_examples()
    print("WebOS MCP naming and counting examples passed")
    if args.request:
        for canonical in catalog(json.loads(args.request.read_text())["tools"]):
            print(canonical)
