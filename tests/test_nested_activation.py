import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.nested_activation import allowed,aggregates,experiment,transition
from src.identity_inheritance import roots
from src.reciprocal_mesh import digest
from scripts.verify_nested_activation import verify

class NestedActivationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=experiment()

    def test_boundary_geometry(self):
        self.assertTrue(allowed(0,1,"tile"))
        self.assertFalse(allowed(2,3,"tile"))
        self.assertTrue(allowed(2,3,"region"))
        self.assertFalse(allowed(5,6,"region"))
        self.assertTrue(allowed(0,143,"open"))
        with self.assertRaises(ValueError):
            allowed(0,1,"missing")

    def test_aggregate_structure(self):
        a=aggregates(roots(369))
        self.assertEqual(len(a),165)
        self.assertEqual(a["global"],sum(v for k,v in a.items() if k.startswith("region:")))
        self.assertEqual(a["global"],sum(v for k,v in a.items() if k.startswith("tile:")))

    def test_independent_replay(self):
        self.assertEqual(verify(self.data),18)
        self.assertEqual(self.data,experiment())

    def test_matched_selections_and_boundaries(self):
        cases=self.data["cases"]
        for i in range(0,len(cases),3):
            a,b,c=cases[i:i+3]
            for x,y,z in zip(a["history"],b["history"],c["history"]):
                self.assertEqual(x["selected"],y["selected"])
                self.assertEqual(y["selected"],z["selected"])
                self.assertEqual(len(x["transfers"]),len(z["transfers"]))
            self.assertLessEqual(a["admitted"],b["admitted"])
            self.assertLessEqual(b["admitted"],c["admitted"])
            self.assertEqual(c["attempted"],c["admitted"])
            if a["topology"]=="reflection":
                self.assertEqual(a["admitted"],0)
                self.assertEqual(b["admitted"],0)

    def test_tampering(self):
        for kind in ("flux","selection","split"):
            bad=copy.deepcopy(self.data)
            e=bad["cases"][0]["history"][0]
            if kind=="flux": e["flux"]["global"]=1
            elif kind=="selection": e["selected"][0]=144
            else: e["splits"][0]["children"][0]["balance"]+=1
            e["digest"]=digest({k:v for k,v in e.items() if k!="digest"})
            with self.assertRaises(ValueError):
                verify(bad)

if __name__=="__main__":
    unittest.main()
