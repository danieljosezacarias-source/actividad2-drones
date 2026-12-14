import unittest,itertools
from dataclasses import replace
from model import Model, Solution, insert, dominates
from generate import generate
from exact_bb.solver import solve as bb
from geo_heuristic.solver import solve as geo
from metaheuristic.solver import solve as sa
from main import hypervolume, diversity

class AuditTests(unittest.TestCase):
    def test_pareto(self):
        f=[]
        for v in [(2,2,2),(1,3,2),(1,2,2),(1,2,2),(1,2,1)]: insert(f,Solution((),(),v))
        self.assertEqual([s.objectives for s in f],[(1,2,1)])
        self.assertFalse(dominates((1,2,3),(1,2,3)))
        self.assertFalse(dominates((1,3,1),(2,2,1)))
    def test_hv_empty_and_overlap(self):
        self.assertEqual(hypervolume([]),0)
        self.assertAlmostEqual(hypervolume([(0.5,0.5,0.5),(1.2,0,0)]),0.125)
        self.assertAlmostEqual(hypervolume([(0,0,0),(.5,.5,.5)]),1)
        self.assertEqual(diversity([(0,0,0)]),0)
    def test_generated_and_reproducible(self):
        for n in (10,15,20,25):
            m=Model.load(f'datasets/N{n}.json')
            self.assertEqual(m.n,n); self.assertGreaterEqual(len(m.polygons),3)
            self.assertEqual(generate(n),generate(n)); f,_=geo(m,0); self.assertTrue(f)
            self.assertTrue(all(m.validate(s) for s in f))
    def test_invalid_risk(self):
        d=generate(4); d['sensitive'][0]['weight']=-1
        with self.assertRaises(ValueError): Model(d)
    def test_infeasible_and_invalid_order(self):
        d=generate(3); d['battery_capacity']=.01; m=Model(d)
        self.assertIsNone(m.evaluate([1,2,3])); self.assertIsNone(m.evaluate([1,1,3])); self.assertFalse(bb(m,node_limit=None)[0])
    def test_all_methods_and_seed(self):
        m=Model(generate(6))
        for solver,kw in [(bb,{'node_limit':500}),(geo,{}),(sa,{'iterations':200})]:
            a,info=solver(m,seed=12,**kw); b,_=solver(m,seed=12,**kw)
            self.assertEqual(a,b); self.assertTrue(a); self.assertTrue(all(m.validate(s) for s in a))
            self.assertFalse(m.validate(replace(a[0],route=(0,1,1,0))))
            if solver==sa: self.assertGreater(info['uphill_accepted'],0)
    def test_exact_multiple_maps(self):
        for n in (4,5,6):
            m=Model(generate(n)); expected=[]
            for order in itertools.permutations(range(1,n+1)):
                s=m.evaluate(order)
                if s: insert(expected,s)
            actual,info=bb(m,node_limit=None); self.assertTrue(info['complete'])
            self.assertEqual({s.objectives for s in actual},{s.objectives for s in expected})
