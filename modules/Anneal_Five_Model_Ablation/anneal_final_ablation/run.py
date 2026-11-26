from pathlib import Path
import pandas as pd,time,warnings,sys
from path_model import solve_case as path
from position_model import solve_case as pos
warnings.filterwarnings('ignore',message='Unrecognized options detected')
R=Path(__file__).parent;rows=[]
for case in sys.argv[1:] or ['core','tight_60','loose_180','scaled_42','scaled_56','orders_500_m12','orders_1000_m24']:
 for name,g,c in [('M2',False,False),('M3',True,False),('M4',False,True),('M5',True,True),('M1',None,None)]:
  t=time.perf_counter();inp=R/(case+'_input.txt');a=pos(inp) if name=='M1' else path(inp,g,c);a.update(method=name,instance=case,wall_sec=time.perf_counter()-t);rows.append(a);pd.DataFrame(rows).to_csv(R/'results.csv',index=False);print(case,name,a.get('status_moves'),a.get('status_cost'),a.get('moves'),a.get('cost'),round(a['wall_sec'],3),flush=True)
