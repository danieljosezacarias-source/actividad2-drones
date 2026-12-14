"""Run reproducible benchmarks and export Pareto fronts, metrics and plots."""
import argparse, csv, json, math, statistics as st, time, tracemalloc
from pathlib import Path
from dataclasses import asdict
from model import Model, insert
from exact_bb.solver import solve as bb
from geo_heuristic.solver import solve as geo
from metaheuristic.solver import solve as sa
METHODS={'BB':bb,'GEO':geo,'SA':sa}

def hv2(points):
    area=0.; best=1.
    for x,y in sorted(points):
        if y<best: area+=(1-x)*(best-y); best=y
    return area

def hypervolume(points):
    """Union of dominated boxes to common reference (1,1,1)."""
    points=[p for p in points if all(x<=1 for x in p)]
    xs=sorted(set([p[0] for p in points]+[1.])); return sum((b-a)*hv2([(p[1],p[2]) for p in points if p[0]<=a]) for a,b in zip(xs,xs[1:]))

def diversity(points):
    pairs=[math.dist(a,b) for i,a in enumerate(points) for b in points[i+1:]]
    return st.mean(pairs) if pairs else 0.

def save_csv(path,rows):
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def run(paths,out,replicas,nodes,iterations):
    out.mkdir(parents=True,exist_ok=True); rows=[]; summary=[]; fronts={}; prep=[]
    for path in paths:
        tracemalloc.start(); t=time.perf_counter(); m=Model.load(path); elapsed=time.perf_counter()-t; _,peak=tracemalloc.get_traced_memory(); tracemalloc.stop(); prep.append(dict(N=m.n,seconds=elapsed,peak_KiB=peak/1024))
        runs=[]
        for name,solver in METHODS.items():
            for seed in range(replicas):
                kw={'node_limit':nodes} if name=='BB' else {'iterations':iterations} if name=='SA' else {}
                tracemalloc.start(); t=time.perf_counter(); f,info=solver(m,seed=seed,**kw); elapsed=time.perf_counter()-t; _,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
                if not f or not all(m.validate(s) for s in f): raise RuntimeError(f'No valid front: {path} {name} {seed}')
                runs.append((name,seed,f,info,elapsed,peak)); print(f'N={m.n} {name} seed={seed}: {elapsed:.3f}s, {len(f)} points, complete={info["complete"]}',flush=True)
        all_s=[s for _,_,f,*_ in runs for s in f]; lo=[min(s.objectives[k] for s in all_s) for k in range(3)]; hi=[max(s.objectives[k] for s in all_s) for k in range(3)]; spans=[max(1.,b-a)*1.1 for a,b in zip(lo,hi)]
        fronts[str(m.n)]={'normalization':{'min':lo,'span':spans,'reference':[1,1,1]},'methods':{}}
        for name,seed,f,info,elapsed,peak in runs:
            p=[tuple((x-a)/b for x,a,b in zip(s.objectives,lo,spans)) for s in f]
            rows.append(dict(N=m.n,algorithm=name,seed=seed,seconds=elapsed,peak_KiB=peak/1024,feasible=info['feasible'],solutions=len(f),reason=info['reason'],hypervolume=hypervolume(p),diversity=diversity(p),complete=info['complete'],nodes=info.get('nodes',''),pruned=info.get('pruned',''),energy_pruned=info.get('energy_pruned',''),uphill_accepted=info.get('uphill_accepted','')))
            fronts[str(m.n)]['methods'].setdefault(name,{'runs':[]})['runs'].append(dict(seed=seed,info=info,front=[asdict(s) for s in f]))
        for name in METHODS:
            rr=[r for r in rows if r['N']==m.n and r['algorithm']==name]; pooled=[]
            for nm,_,f,*_ in runs:
                if nm==name:
                    for s in f: insert(pooled,s)
            fronts[str(m.n)]['methods'][name]['pooled']=[asdict(s) for s in pooled]
            row=dict(N=m.n,algorithm=name)
            for k in ('seconds','peak_KiB','solutions','hypervolume','diversity'):
                vals=[r[k] for r in rr]; row[k+'_mean']=st.mean(vals); row[k+'_sd']=st.stdev(vals) if len(vals)>1 else 0.
            row['seconds_median']=st.median(r['seconds'] for r in rr); row['seconds_min']=min(r['seconds'] for r in rr); row['seconds_max']=max(r['seconds'] for r in rr); row['peak_KiB_max']=max(r['peak_KiB'] for r in rr); row['complete_runs']=sum(r['complete'] for r in rr); row['pooled_solutions']=len(pooled); summary.append(row)
        save_csv(out/'replicas.csv',rows); save_csv(out/'summary.csv',summary); save_csv(out/'preprocessing.csv',prep); (out/'fronts.json').write_text(json.dumps(fronts,indent=2),encoding='utf-8')
    plot(summary,fronts,out)

def plot(rows,fronts,out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 13,'axes.labelsize':13,'legend.fontsize':12,'xtick.labelsize':12,'ytick.labelsize':12})
    for metric,label,file in [('seconds','Tiempo medio (s)','time'),('hypervolume','Hipervolumen normalizado','hypervolume'),('diversity','Distancia euclídea media normalizada','diversity')]:
        fig,ax=plt.subplots(figsize=(6.3,3.0))
        for name in METHODS:
            r=sorted([x for x in rows if x['algorithm']==name],key=lambda x:x['N']); ax.errorbar([x['N'] for x in r],[x[metric+'_mean'] for x in r],yerr=[x[metric+'_sd'] for x in r],marker='o',capsize=3,label=name)
        if metric=='seconds': ax.set_yscale('log')
        ax.set(xlabel='N (destinos)',ylabel=label,xticks=sorted(set(x['N'] for x in rows))); ax.grid(alpha=.25); ax.legend(); fig.tight_layout(); fig.savefig(out/f'{file}.png',dpi=180); plt.close(fig)
    for n,data in fronts.items():
        fig,ax=plt.subplots(figsize=(6.3,3.5)); markers={'BB':'o','GEO':'s','SA':'^'}
        for name,v in data['methods'].items():
            p=[s['objectives'] for s in v['pooled']]; ax.scatter([x[0] for x in p],[x[1] for x in p],s=[30+12*x[2] for x in p],marker=markers[name],alpha=.65,label=name)
        ax.set(xlabel='Distancia (u.d.)',ylabel='Riesgo acumulado',title=f'N={n}: frentes agrupados; tamaño = recargas'); ax.legend(); ax.grid(alpha=.25); fig.tight_layout(); fig.savefig(out/f'pareto_N{n}.png',dpi=180); plt.close(fig)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--instance',nargs='+',default=[f'datasets/N{n}.json' for n in (10,15,20,25)]); p.add_argument('--out',default='results'); p.add_argument('--replicas',type=int,default=5); p.add_argument('--nodes',type=int,default=5000,help='0 = unlimited (small instances only)'); p.add_argument('--iterations',type=int,default=1000); a=p.parse_args()
    if a.replicas<1 or a.nodes<0 or a.iterations<4: p.error('invalid budget')
    run(a.instance,Path(a.out),a.replicas,a.nodes or None,a.iterations)
if __name__=='__main__': main()
