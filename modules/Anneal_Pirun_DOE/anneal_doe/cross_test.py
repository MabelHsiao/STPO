from doe import *
if __name__=='__main__':
    jobs=[(f'parentonly_{int(p*100)}',168,5,5,.5,p,0,s,'open') for p in [.2,.4] for s in range(1,11)]
    out=[]
    with ProcessPoolExecutor(max_workers=4) as ex:
        for f in as_completed([ex.submit(run,j) for j in jobs]):out.append(f.result())
    pd.DataFrame(out).sort_values(['design','seed']).to_csv(R/'cross_policy_results.csv',index=False)
