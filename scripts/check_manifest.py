"""Check the integrity of preserved original archive members."""
import csv
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with (root / 'docs/source_manifest.csv').open(newline='', encoding='utf-8') as stream:
    rows = list(csv.DictReader(stream))
for row in rows:
    path = root / row['repository_path']
    content = path.read_bytes()
    if len(content) != int(row['bytes']) or hashlib.sha256(content).hexdigest() != row['sha256']:
        raise SystemExit(f'Integrity check failed: {path.relative_to(root)}')
print(f'Integrity verified: {len(rows)} preserved archive members')
