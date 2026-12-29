"""Read-only, lossless bounded DSL projection; no semantic PASS assertion or writes."""
import argparse
import json
from pathlib import Path
import yaml

parser = argparse.ArgumentParser()
parser.add_argument("definition")
parser.add_argument("--root", default="")
parser.add_argument("--start", type=int, default=0)
parser.add_argument("--count", type=int, default=30)
args = parser.parse_args()
document = yaml.load(Path(args.definition).read_text(), Loader=yaml.CSafeLoader)
nodes = []

def traverse(value, path):
    if isinstance(value, dict):
        if "id" in value and "kind" in value:
            nodes.append((path, value))
        for key, child in value.items():
            traverse(child, path + "/" + key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            traverse(child, path + "/" + str(index))

traverse(document.get("flow", []), "flow")
if args.root:
    root_path = next(path for path, node in nodes if node["id"] == args.root)
    nodes = [(path, node) for path, node in nodes if path == root_path or path.startswith(root_path + "/")]

symbols = {}
symbol_values = []

def compact(value, nested=False):
    if isinstance(value, dict):
        if nested and "id" in value and "kind" in value:
            return {"stepRef": value["id"]}
        return {key: compact(child, True) for key, child in value.items()}
    if isinstance(value, list):
        return [compact(child, True) for child in value]
    return value

def intern(value):
    if isinstance(value, (dict, list)):
        key = json.dumps(value, ensure_ascii=False, sort_keys=True)
        if len(key) > 240:
            if key not in symbols:
                symbols[key] = len(symbol_values)
                symbol_values.append(value)
            return {"symbol": symbols[key]}
    return value

print(json.dumps({"definition": document["id"], "nodes": len(nodes), "range": [args.start, args.start + args.count]}, ensure_ascii=False))
if not args.root and args.start == 0:
    print(json.dumps({key: document.get(key) for key in ("inputs", "outputs", "availability", "unresolved", "failureBoundary", "continuations")}, ensure_ascii=False))
for path, node in nodes[args.start:args.start + args.count]:
    fields = compact(node)
    print(json.dumps({"path": path, **{key: intern(value) for key, value in fields.items()}}, ensure_ascii=False))
for index, value in enumerate(symbol_values):
    print(json.dumps({"symbol": index, "value": value}, ensure_ascii=False))
