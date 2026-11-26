import arc,path_model,pandas as pd,time,sys,warnings
from pathlib import Path
warnings.filterwarnings('ignore',message='Unrecognized options detected')
R=arc.R;meta=pd.read_csv(R/'cases.csv');mode=sys.argv[1] if len(sys.argv)>1 else 'base';out=[];he=[]
if mode=='base':meta=meta[meta.suite!='large']
else:meta=meta[(meta.suite=='large')&meta.case.str.contains('_'+(sys.argv[2] if len(sys.argv)>2 else '1')+'_')]
for r in meta.itertuples():
 p=R/'inputs'/f'{r.case}.txt';M,H=int(p.read_text().split()[0]),int(r.initial_high)
 if mode=='base':
  for rule in ['EDD','SA-EDD','MS','Family-first']:he.extend(arc.dispatch(p,H,rule))
  pd.DataFrame(he).to_csv(R/'dispatch_results.csv',index=False)
 if M==H:
  for method,g,c in ([('M3',True,False),('M5',True,True)] if mode=='base' else [('M2',False,False),('M3',True,False),('M5',True,True)]):
   t=time.perf_counter();a=path_model.solve_case(p,g,c);a.update(method=method,initial_high=H,suite=r.suite,wall_sec=time.perf_counter()-t);a['total_vars']=2*a['paths']+a['grouped_assign_vars']+1;out.append(a)
 t=arc.solve(p,H);t['suite']=r.suite
 if t['status_moves']==2 or t.get('status_cost')==2:
  old=t;t=arc.solve(p,H,presolve=False);t.update(suite=r.suite,initial_status_moves=old['status_moves'],initial_status_cost=old.get('status_cost'))
 out.append(t);pd.DataFrame(out).to_csv(R/(f'{mode}_exact.csv' if mode=='base' else f'large_seed{sys.argv[2] if len(sys.argv)>2 else 1}.csv'),index=False);print(r.case,H,[(x['method'],x.get('status_moves'),x.get('status_cost'),x.get('moves'),round(x['wall_sec'],3)) for x in out if x['case']==r.case and x['initial_high']==H],flush=True)
