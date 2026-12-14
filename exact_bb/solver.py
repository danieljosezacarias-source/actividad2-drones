"""Depth-first Pareto B&B; outgoing-arc bounds and optimistic battery pruning."""
from math import ceil
from model import insert, EPS
from geo_heuristic.solver import solve as geometric

def solve(m,seed=0,node_limit=5000):
    front,initial=geometric(m,seed)
    visited=pruned=energy_pruned=feasible=leaves=0
    cutoff=False
    def dfs(u,remaining,order,dist,risk,energy,battery):
        nonlocal visited,pruned,energy_pruned,feasible,leaves,cutoff
        if node_limit is not None and visited>=node_limit:
            cutoff=True; return
        visited+=1
        if not remaining:
            leaves+=1
            s=m.evaluate(order)
            if s:
                feasible+=1; insert(front,s)
            return
        # Relax successor uniqueness; every remaining vertex and u needs one arc.
        bound=[dist,risk,energy]
        for v in (u,*remaining):
            for k in range(3): bound[k]+=m.minimum[v][k]
        # Conservative numerical margin: objectives are rounded to 8 decimals.
        margin=EPS*(m.n+2)
        lower=(bound[0]-margin,bound[1]-margin,max(0,ceil((bound[2]-margin)/m.capacity)-1))
        if any(all(a<=b for a,b in zip(s.objectives,lower)) for s in front):
            pruned+=1; return
        for v in sorted(remaining,key=lambda v:(m.weights[u][v][0]+m.weights[u][v][1],v)):
            w=m.weights[u][v]
            # Optimistic charge: always recharge at stations, so no policy can
            # have more charge on this same prefix. This is only a feasibility test.
            if w[2]>battery+EPS:
                energy_pruned+=1; continue
            next_battery=m.capacity if v in m.stations else battery-w[2]
            dfs(v,remaining-{v},order+(v,),dist+w[0],risk+w[1],energy+w[2],next_battery)
            if cutoff: break
    dfs(0,set(range(1,m.n+1)),(),0.,0.,0.,m.capacity)
    return front,{'nodes':visited,'pruned':pruned,'energy_pruned':energy_pruned,'leaves':leaves,'feasible':feasible+initial['feasible'],'complete':not cutoff,'reason':'node_limit' if cutoff else 'exhausted'}
