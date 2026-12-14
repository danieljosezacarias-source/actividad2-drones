"""Visibility-path closure + multi-weight randomized nearest-neighbor construction."""
import random
from model import insert

def solve(m,seed=0,trials=24):
    rng=random.Random(seed); front=[]; feasible=0; evaluated=0
    scales=[max(w[k] for row in m.weights for w in row) or 1 for k in range(3)]
    for t in range(trials):
        alpha=(t%8)/7; energy_weight=0.25 if t>=16 else 0.; remaining=set(range(1,m.n+1)); order=[]; u=0
        while remaining:
            def score(v):
                w=m.weights[u][v]
                return ((1-energy_weight)*(alpha*w[0]/scales[0]+(1-alpha)*w[1]/scales[1])+energy_weight*w[2]/scales[2],v)
            ranked=sorted(remaining,key=score)
            v=ranked[0] if t<8 else rng.choice(ranked[:min(3,len(ranked))]) if rng.random()<0.25 else ranked[0]
            order.append(v); remaining.remove(v); u=v
        s=m.evaluate(order); evaluated+=1
        if s: feasible+=1; insert(front,s)
    # Reproducible randomized fallback if greedy constructions all fail.
    if not front:
        for _ in range(100):
            order=list(range(1,m.n+1)); rng.shuffle(order); s=m.evaluate(order); evaluated+=1
            if s: feasible+=1; insert(front,s)
    return front,{'trials':trials,'evaluated':evaluated,'feasible':feasible,'complete':False,'reason':'construction_budget'}
