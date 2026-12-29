#!/usr/bin/env python3
"""Read-only lossless projection for partition-0 manual semantic review; never emits PASS.

Every repeated evidence/disposition object is interned in a printed dictionary.
Optional start/end select top-level flow steps; metadata is always printed.
"""
import json
import sys
from pathlib import Path
import yaml

root = Path(__file__).resolve().parents[1]
doc = yaml.load((root / sys.argv[1]).read_text(), Loader=yaml.CSafeLoader)
start = int(sys.argv[2]) if len(sys.argv) > 2 else 0
end = int(sys.argv[3]) if len(sys.argv) > 3 else len(doc['flow'])
interned = {}
values = {}

def project(value, key=None):
    if key in ('evidence', 'handlerEvidence', 'effectDisposition'):
        encoded = json.dumps(value, ensure_ascii=False, sort_keys=True)
        if encoded not in interned:
            name = 'D' + str(len(interned))
            interned[encoded] = name
            values[name] = value
        return {'dictionaryRef': interned[encoded]}
    if isinstance(value, dict):
        return {k: project(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [project(v) for v in value]
    return value

print('FLOW_RANGE', start, end, 'OF', len(doc['flow']))
print('DEFINITION', json.dumps(project({**doc, 'flow': doc['flow'][start:end]}), ensure_ascii=False, separators=(',', ':')))
for name, value in values.items():
    print(name, json.dumps(value, ensure_ascii=False, separators=(',', ':')))
