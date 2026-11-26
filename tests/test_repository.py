import csv
import subprocess
import sys
import unittest
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'modules/IJPR_v8_M7_TOU_Validation/v8_study'

class RepositoryTests(unittest.TestCase):
    def test_fixed_input_matches_archive(self):
        self.assertEqual((ROOT/'data/I1_solver_input.txt').read_text().split(), (CORE/'inputs/I1.txt').read_text().split())
        with (ROOT/'data/I1_fixed_batches_Table_S3.csv').open(encoding='utf-8', newline='') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows), 28)
        self.assertEqual(sum(int(r['wafers']) for r in rows), 4062)

    def test_presets_reference_existing_inputs(self):
        for path in (ROOT/'configs').glob('*.yaml'):
            cfg=yaml.safe_load(path.read_text())
            if cfg.get('action')=='solve':
                self.assertTrue(all((CORE/'inputs'/f'{case}.txt').is_file() for case in cfg['cases']), path.name)

    def test_manifest(self):
        subprocess.run([sys.executable, str(ROOT/'scripts/check_manifest.py')],check=True)

    def test_archived_i1(self):
        with (CORE/'results.csv').open() as f:
            rows=[r for r in csv.DictReader(f) if r['case']=='I1' and r['model']=='M7' and r['solver']=='highs']
        self.assertEqual(len(rows),1)
        self.assertEqual(int(rows[0]['W']),2400)
        self.assertAlmostEqual(float(rows[0]['C']),6663.206833333334,places=6)

if __name__=='__main__':
    unittest.main()
