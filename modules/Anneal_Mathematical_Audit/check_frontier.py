from pathlib import Path
import sys, csv, shutil
R=Path(__file__).parent
# use bundled solver
from cooling_no_presolve import solve_case
inp=R/'core_input.txt'
points=[0,108,109,157,158,217,218,261,262,446,447]
rows=[]
for b in points:
 r=solve_case(inp,buffer=b,integer_assignment=True);rows.append(dict(buffer=b,**r));print(b,r.get('status_moves'),r.get('status_cost'),r.get('moves'),r.get('cost'),flush=True)
keys=list(dict.fromkeys(k for row in rows for k in row));
with (R/'frontier_path_endpoints_no_presolve.csv').open('w') as f:
 w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)
