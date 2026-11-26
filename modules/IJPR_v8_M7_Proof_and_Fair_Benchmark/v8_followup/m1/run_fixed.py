from pathlib import Path
import sys,time,csv,json
import position_model
from scipy.optimize import milp
import numpy as np
R=Path(__file__).resolve().parent;solver=sys.argv[1];budget=float(sys.argv[2]);out=R/solver;out.mkdir(exist_ok=True);inp=out/'I7.txt';inp.write_bytes((R/'I7.txt').read_bytes())
if solver=='cbc':
 sys.path.insert(0,str(R.parent/'thermal'));import cbc_backend;backend=cbc_backend.milp
else:backend=milp
def instrument(c,**kw):
 kw['options'].update(time_limit=budget,presolve=True,mip_rel_gap=0,mip_abs_gap=0,threads=1,random_seed=0);t=time.perf_counter();r=backend(np.rint(c*24000),**kw);rec=dict(status=int(r.status),message=r.message,scaled_primal=r.fun,scaled_dual=getattr(r,'mip_dual_bound',None),gap=getattr(r,'mip_gap',None),nodes=getattr(r,'mip_node_count',None),sec=time.perf_counter()-t);(out/'stage.json').write_text(json.dumps(rec,indent=2,default=float));print(rec,flush=True)
 if r.fun is not None:r.fun/=24000
 if getattr(r,'mip_dual_bound',None) is not None:r.mip_dual_bound/=24000
 return r
position_model.milp=instrument;t=time.perf_counter()
try:r=position_model.solve_case(inp,fixed_w=12450)
except Exception as ex:r={'error':repr(ex)}
r.update(solver=solver,budget=budget,wall_sec=time.perf_counter()-t,fixed_W=12450);(out/'result.json').write_text(json.dumps(r,indent=2,default=float));print(r,flush=True)
