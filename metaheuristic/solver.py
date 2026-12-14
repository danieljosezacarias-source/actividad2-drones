"""Simulated annealing on permutations, with changing scalarization and Pareto archive."""
import math, random
from model import insert
from geo_heuristic.solver import solve as geometric

def solve(m,seed=0,iterations=1000):
    rng=random.Random(seed); front,initial=geometric(m,seed)
    if not front: return front,{'iterations':0,'complete':False,'feasible':0,'reason':'no_initial_solution'}
    scales=[max(s.objectives[k] for s in front) or 1 for k in range(3)]
    accepted=0; uphill=0; feasible=initial['feasible']
    # Four independent cooling phases diversify distance, risk and recharge priorities.
    for phase in range(4):
        current=rng.choice(front); weights=[rng.expovariate(1) for _ in range(3)]; total=sum(weights); weights=[w/total for w in weights]
        def score(s): return sum(w*x/z for w,x,z in zip(weights,s.objectives,scales))
        count=iterations//4+(phase<iterations%4)
        for i in range(count):
            order=list(current.route[1:-1]); a,b=sorted(rng.sample(range(m.n),2)) if m.n>1 else (0,0)
            move=rng.randrange(3)
            if move==0: order[a:b+1]=reversed(order[a:b+1])
            elif move==1: order[a],order[b]=order[b],order[a]
            else: order.insert(b,order.pop(a))
            candidate=m.evaluate(order)
            if candidate is None: continue
            feasible+=1; insert(front,candidate)
            delta=score(candidate)-score(current); temp=0.15*(0.002/0.15)**(i/max(1,count-1))
            if delta<=0 or rng.random()<math.exp(-delta/temp): current=candidate; accepted+=1; uphill+=int(delta>0)
    return front,{'iterations':iterations,'accepted':accepted,'uphill_accepted':uphill,'feasible':feasible,'complete':False,'reason':'iteration_budget'}
