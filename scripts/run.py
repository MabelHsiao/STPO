"""Run an archived experiment in a new workspace, leaving frozen evidence intact."""
import argparse
import itertools
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'modules/IJPR_v8_M7_TOU_Validation/v8_study'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    args = parser.parse_args()
    cfg = yaml.safe_load(args.config.read_text())
    if not isinstance(cfg, dict):
        parser.error('config must be a mapping')
    action = cfg.get('action')
    common = {'action', 'output_dir'}
    solve_keys = {'cases', 'models', 'solvers', 'limit_seconds', 'presolve', 'ablation'}
    if action not in ('solve', 'verify', 'replay') or set(cfg) != (common | solve_keys if action == 'solve' else common):
        parser.error('invalid or missing configuration keys; see configs/*.yaml')
    output = (ROOT / cfg['output_dir']).resolve()
    if not output.is_relative_to(ROOT / 'runs') or output == ROOT / 'runs':
        parser.error('output_dir must be a child of runs/')
    if output.exists():
        parser.error(f'output already exists: {output}; select a new output_dir')
    if action == 'solve':
        for key, allowed in [('models', {'M6', 'M7'}), ('solvers', {'highs', 'cbc'})]:
            if not isinstance(cfg[key], list) or not cfg[key] or any(x not in allowed for x in cfg[key]):
                parser.error(f'invalid {key}')
        if not isinstance(cfg['cases'], list) or not cfg['cases'] or any(not isinstance(c,str) or not re.fullmatch(r'[A-Za-z0-9_]+',c) or not (SOURCE/'inputs'/f'{c}.txt').is_file() for c in cfg['cases']):
            parser.error('unknown case')
        if type(cfg['limit_seconds']) not in (int,float) or not 0 < cfg['limit_seconds'] <= 86400 or any(type(cfg[k]) is not bool for k in ('presolve','ablation')):
            parser.error('invalid time limit or boolean flag')
    output.mkdir(parents=True)
    (output/'config.yaml').write_text(yaml.safe_dump(cfg, sort_keys=False))
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    if action == 'replay':
        with (output/'replay.json').open('w') as out:
            subprocess.run([sys.executable,str(ROOT/'decoder_replay/I7_decoder_replay.py')],stdout=out,env=env,check=True)
        print(output/'replay.json')
        return
    work = output/'workspace'
    shutil.copytree(SOURCE, work)
    if action == 'verify':
        subprocess.run([sys.executable,'verify.py'],cwd=work,env=env,check=True)
        return
    for f in ('results.csv','ablation.csv','stages.csv','independent_audit.csv'):
        (work/f).unlink(missing_ok=True)
    shutil.rmtree(work/'schedules',ignore_errors=True)
    (work/'schedules').mkdir()
    driver = 'import study,sys; study.run_case(sys.argv[1],sys.argv[2],sys.argv[3],ablate=sys.argv[4]=="True",limit=float(sys.argv[5]),presolve=sys.argv[6]=="True")'
    for case,model,solver in itertools.product(cfg['cases'],cfg['models'],cfg['solvers']):
        subprocess.run([sys.executable,'-c',driver,case,model,solver,str(cfg['ablation']),str(cfg['limit_seconds']),str(cfg['presolve'])],cwd=work,env=env,check=True)
    print('Inspect stages.csv for solver status; a completed driver does not imply optimality.')
    print(work)


if __name__ == '__main__':
    main()
