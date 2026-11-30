import copy
import random
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.reciprocal_mesh import exchange,pairs,run,experiment,initial,digest
from src.weighted_domain import select
from scripts.verify_reciprocal_mesh import verify

class ReciprocalTests(unittest.TestCase):
    def test_exact_exchange(self):
        start=(36,0)+(0,)*142
        end,receipts=exchange(start,((0,1),))
        self.assertEqual(end[:2],(27,9))
        self.assertEqual(receipts,[[0,1,9]])
        self.assertEqual(sum(end),sum(start))
        self.assertEqual(exchange((0,36)+(0,)*142,((0,1),))[1],[[0,1,-9]])

    def test_equilibrium_and_odd_gap(self):
        state=(3,3,4,5)+(0,)*140
        self.assertEqual(exchange(state,((0,1),(2,3)))[0],state)

    def test_refuse(self):
        state=initial(369)
        for edges in (((0,0),),((1,0),),((0,144),),((0,1),(1,2)),((True,2),)):
            with self.assertRaises(ValueError):
                exchange(state,edges)
        with self.assertRaises(ValueError):
            exchange((-1,)+(0,)*143,())
        with self.assertRaises(ValueError):
            exchange(state,tuple((2*i,2*i+1) for i in range(19)))
        with self.assertRaises(ValueError):
            pairs(frozenset(range(36)),"unknown")

    def test_matching_invariants(self):
        for p in ("uniform","inward","outward","gaussian","nested"):
            rng=random.Random(369)
            for t in range(36):
                active=select(p,t,rng)
                for g in ("local","reflection"):
                    edges=pairs(active,g)
                    used=[i for edge in edges for i in edge]
                    self.assertEqual(len(used),len(set(used)))
                    self.assertTrue(set(used)<=active)
                    self.assertLessEqual(len(edges),18)

    def test_replay_and_regression(self):
        data=experiment()
        self.assertEqual(verify(data),30)
        self.assertEqual(data,experiment())
        for c in data["cases"]:
            self.assertLessEqual(c["energy_after"],c["energy_before"])
            self.assertLessEqual(c["used_edges"],c["edge_budget"])
        self.assertEqual(run("uniform","local",369),data["cases"][0])

    def test_corruption(self):
        data=experiment()
        changed=copy.deepcopy(data)
        e=changed["cases"][0]["history"][0]
        e["state"][0]+=1
        e["state"][1]-=1
        e["digest"]=digest({k:v for k,v in e.items() if k!="digest"})
        with self.assertRaises(ValueError):
            verify(changed)
        changed=copy.deepcopy(data)
        changed["cases"][0]["history"][0]["transfers"].clear()
        with self.assertRaises(ValueError):
            verify(changed)
        changed=copy.deepcopy(data)
        changed["cases"][0]["tip"]="0"*64
        with self.assertRaises(ValueError):
            verify(changed)

if __name__=="__main__":
    unittest.main()
