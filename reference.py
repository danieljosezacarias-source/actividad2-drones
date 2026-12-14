"""Extra exact reference on N=10, outside the fixed-budget experiment."""
import json,time
from dataclasses import asdict
from pathlib import Path
from model import Model
from exact_bb.solver import solve
from main import hypervolume
if __name__=='__main__':
    m=Model.load('datasets/N10.json'); t=time.perf_counter(); f,info=solve(m,node_limit=None); elapsed=time.perf_counter()-t
    assert info['complete'] and all(m.validate(s) for s in f)
    norm=json.loads(Path('results/fronts.json').read_text())['10']['normalization']
    p=[tuple((x-a)/b for x,a,b in zip(s.objectives,norm['min'],norm['span'])) for s in f]
    # Reference shares experimental scaling, which need not bound newly found points.
    result={'seconds_untraced':elapsed,'info':info,'front':[asdict(s) for s in f],'hypervolume_experimental_scale':hypervolume(p)}
    Path('results/exact_N10.json').write_text(json.dumps(result,indent=2)); print(elapsed,info,len(f),result['hypervolume_experimental_scale'])
