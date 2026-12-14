import itertools, unittest
from model import Model, intersects, visible, exposure, insert, Solution
from exact_bb.solver import solve
from main import hypervolume, diversity
class Tests(unittest.TestCase):
    def test_intersections(self):
        self.assertTrue(intersects((0,0),(2,2),(0,2),(2,0)))
        self.assertTrue(intersects((0,0),(2,0),(1,0),(3,0)))
        self.assertTrue(intersects((0,0),(1,0),(1,0),(1,1)))
        self.assertFalse(intersects((0,0),(1,0),(2,0),(3,0)))
        p=[[(1,1),(3,1),(3,3),(1,3)]]
        self.assertFalse(visible((0,2),(4,2),p)); self.assertFalse(visible((1.5,1.5),(2,2),p)); self.assertFalse(visible((0,1),(4,1),p)); self.assertTrue(visible((0,0),(4,0),p))
    def test_exposure(self):
        self.assertAlmostEqual(exposure((-2,0),(2,0),(0,0),1),2)
        self.assertAlmostEqual(exposure((0,0),(2,0),(0,0),1),1)
    def small(self):
        return Model({'hub':{'xy':[0,0]},'destinations':[{'xy':p,'recharge':r} for p,r in [([3,0],True),([5,2],True),([2,4],False),([-2,2],True)]],'no_fly':[[[1,1],[2,1],[2,2],[1,2]]],'sensitive':[{'center':[3,2],'radius':2,'weight':1}],'battery_capacity':9,'wind_x':0.1})
    def test_exact_against_exhaustive(self):
        m=self.small(); brute=[]
        for order in itertools.permutations(range(1,m.n+1)):
            s=m.evaluate(order)
            if s: self.assertTrue(m.validate(s)); insert(brute,s)
        actual,info=solve(m,node_limit=None)
        self.assertTrue(info['complete']); self.assertTrue(brute)
        def vals(f): return {tuple(round(x,7) for x in s.objectives) for s in f}
        self.assertEqual(vals(brute),vals(actual))
    def test_recharge_greedy_against_all_subsets(self):
        m=self.small()
        for order in itertools.permutations(range(1,m.n+1)):
            s=m.evaluate(order); candidates=[v for v in order if v in m.stations]; feasible=[]
            for k in range(len(candidates)+1):
                for charges in itertools.combinations(candidates,k):
                    route=(0,*order,0); weights=[m.weights[a][b] for a,b in zip(route,route[1:])]; trial=Solution(route,charges,(sum(w[0] for w in weights),sum(w[1] for w in weights),k))
                    if m.validate(trial): feasible.append(k)
            self.assertEqual(s.objectives[2] if s else None,min(feasible) if feasible else None)
    def test_metrics(self):
        self.assertAlmostEqual(hypervolume([(0.5,0.5,0.5)]),0.125)
        self.assertAlmostEqual(hypervolume([(0.2,0.5,0.5),(0.5,0.2,0.5)]),0.275)
        self.assertAlmostEqual(diversity([(0,0,0),(1,0,0)]),1)
    def test_no_fly_paths(self):
        m=self.small()
        for row in m.paths:
            for path in row:
                self.assertTrue(all(visible(a,b,m.polygons) for a,b in zip(path,path[1:])))
if __name__=='__main__': unittest.main()
