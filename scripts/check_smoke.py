"""Assert expected numerical smoke-test outputs (not a complete reproduction)."""
import csv
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]/'runs'
with (R/'i1/workspace/results.csv').open() as f:
    rows=list(csv.DictReader(f))
assert len(rows)==1 and int(rows[0]['W'])==2400 and abs(float(rows[0]['C'])-6663.206833333334)<1e-6
with (R/'i1/workspace/stages.csv').open() as f:
    stages=list(csv.DictReader(f))
assert len(stages)==2 and all(s['status']=='0' and s['certified']=='True' for s in stages)
with (R/'verify/workspace/independent_audit.csv').open() as f:
    verified=list(csv.DictReader(f))
assert len(verified)==123 and all(r['verified']=='True' for r in verified)
r=json.loads((R/'replay/replay.json').read_text())
assert r['throughput']==12450 and r['trackin_multisets_identical'] is True
print('All numerical smoke checks passed')
