import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.complete_state import observe,compare,validate,digest
from scripts.complete_state_lab import experiment

class StateTests(unittest.TestCase):
    def setUp(self):
        self.args=(4,"0","37","0")
        self.m={"alpha":9,"beta":3}
        self.r=[["alpha","beta"]]
        self.e={"count":"0","tip":"0"*64}
        self.a=observe(*self.args,self.m,self.r,self.e)

    def test_recurrences(self):
        cases=experiment()["cases"]
        self.assertEqual(len(cases),280)
        self.assertEqual(experiment()["cases"],cases)
        for c in cases:
            result=c["result"]
            self.assertTrue(result["address_equal"])
            if c["name"]=="address_return":
                self.assertEqual(result["address_phase_equal"],result["complete_state_equal"])
            else:
                self.assertTrue(result["address_phase_equal"])
                self.assertEqual(result["complete_state_equal"],c["name"] in ("joint_return","negative_return"))
            if c["name"]=="memory_changed": self.assertEqual(result["changed"],["memory"])
            if c["name"]=="relationships_changed": self.assertEqual(result["changed"],["relationships"])
            if c["name"]=="lineage_changed": self.assertEqual(result["changed"],["evidence_lineage"])

    def test_canonical_and_detached(self):
        b=observe(*self.args,{"beta":3,"alpha":9},[["beta","alpha"]],self.e)
        self.assertEqual(self.a,b)
        self.m["alpha"]=77
        self.r[0][0]="other"
        self.e["count"]="1"
        self.assertEqual(self.a,b)

    def test_refusals(self):
        for m,r,e in [
            ({"alpha":True},self.r,self.e),({"Alpha":1},self.r,self.e),
            (self.m,[["alpha","alpha"]],self.e),
            (self.m,[["alpha","beta"],["beta","alpha"]],self.e),
            (self.m,self.r,{"count":"01","tip":"0"*64}),
            (self.m,self.r,{"count":"0","tip":"x"*64}),
            ({"a"+str(i):0 for i in range(65)},self.r,self.e)]:
            with self.assertRaises(ValueError): observe(*self.args,m,r,e)

    def test_tampering_and_limit(self):
        b=copy.deepcopy(self.a)
        b["content"]["phase"]["relative"]=1
        b["commitment"]=digest(b["content"])
        with self.assertRaises(ValueError): validate(b)
        b=copy.deepcopy(self.a)
        b["content"]["memory"]["alpha"]=10
        with self.assertRaises(ValueError): validate(b)
        # Rehashing a well-formed new content record is possible: no authentication.
        b["commitment"]=digest(b["content"])
        self.assertEqual(validate(b),b)
        self.assertFalse(compare(self.a,b)["complete_state_equal"])

    def test_atlas_depth_is_part_of_address(self):
        b=observe(2,"0","37","0",self.m,self.r,self.e)
        self.assertFalse(compare(self.a,b)["address_equal"])

if __name__=="__main__": unittest.main()
