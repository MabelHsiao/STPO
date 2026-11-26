from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np,pandas as pd, math
from thermal_path import solve_case
R=Path(__file__).parent
P=338; T=1440; M=5

def forced_bound(L,cool=103):
    if cool<=T%P: return 4*M
    forced=0
    for t in sorted(set(L[:,0])):
        if t>=4*P+cool:continue
        k=int((L[:,0]<=t).sum()); cap=max(0,1+(int(t)-cool)//P)
        if cap==0:return -1
        forced=max(forced,math.ceil(k/cap))
    return 4*M-forced if forced<=M else -1

def work(task):
    label,k,mode,H,L=task
    H=H.copy();L=L.copy();cool=103
    if mode=='no_qtime':L[:,0]=2880
    if mode=='no_cooling_delay':cool=0
    inp=R/'instances'/f'{label}_{k:02d}_{mode}.txt'
    np.savetxt(inp,np.vstack([H,L]),fmt='%d',header=f'5 {len(H)} {len(L)}',comments='')
    ans=solve_case(inp,5,cool=cool)
    return dict(series=label,added_low=k,mode=mode,wafers=int(H[:,1].sum()+L[:,1].sum()),low_batches=len(L),bound_batches=min(len(H)+len(L),forced_bound(L,cool)),**ans)

def main():
    (R/'instances').mkdir(exist_ok=True)
    base=np.loadtxt(R/'core_input.txt',dtype=int,skiprows=1);H=base[:14];L=base[14:]
    tasks=[]
    for k in range(4,15):
        for mode in ['actual','no_qtime','no_cooling_delay']:
            tasks.append(('core_nested',k,mode,H,L[:k]))
    for k in [0,1,3,4,6,7,9,10,12,13,15]:
        tasks.append(('analytic',k,'actual',np.tile([2880,150],(20,1)),np.tile([800,150],(k,1))))
    for seed in range(1,11):
        b=pd.read_csv(R/'doe_inputs'/f'scale_1x_s{seed:02d}_batches.csv')
        h=b[b.family==950][['deadline','wafers']].to_numpy(int);l=b[b.family==750].sort_values('deadline')[['deadline','wafers']].to_numpy(int)
        for k in [6,8,10,12,14]:tasks.append((f'doe_s{seed:02d}',k,'actual',h,l[:k]))
    rows=[]
    with ProcessPoolExecutor(max_workers=4) as ex:
        for x in ex.map(work,tasks):
            rows.append(x); print(x['series'],x['added_low'],x['mode'],x.get('moves'),x.get('status_moves'),x.get('status_cost'),flush=True)
            pd.DataFrame(rows).to_csv(R/'results.csv',index=False)
if __name__=='__main__':main()
