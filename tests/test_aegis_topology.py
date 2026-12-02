import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.aegis_topology import experiment,decode,BASE,BACKBONE,TRAIN,HOLDOUT,search

class TopologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=experiment()

    def test_budget_and_constraints(self):
        self.assertEqual(len(self.data["runs"]),9)
        self.assertFalse(set(TRAIN)&set(HOLDOUT))
        self.assertEqual({tuple(e) for e in decode([0]*6)["edges"]},BASE)
        for r in self.data["runs"]:
            self.assertEqual(len(r["trace"]),33)
            self.assertGreaterEqual(r["train"],r["trace"][0]["score"])
            for row in r["trace"]:
                edges={tuple(e) for e in row["graph"]["edges"]}
                self.assertEqual(len(edges),39)
                self.assertTrue(BACKBONE<=edges)
            self.assertEqual(len(r["witness"]),36)

    def test_actual_recovery(self):
        for r in self.data["runs"]+self.data["baselines"]:
            for w in r["witness"]:
                if w["status"]=="RECEIVER_OFFLINE":
                    self.assertIsNone(w["rank"]);self.assertEqual(w["available"],0)
                else:
                    self.assertEqual(w["rank"],min(22,w["available"]))
                    self.assertEqual(w["status"],"RECOVERED" if w["available"]>=22 else "AMBIGUOUS")

    def test_repeatability_and_bounds(self):
        self.assertEqual(self.data["runs"][0]["trace"],search("latent",369)["trace"])
        for z in ([0]*5,[0]*5+[9],[0]*5+[True],(0,)*6):
            with self.assertRaises(ValueError):decode(z)
        with self.assertRaises(ValueError):search("unknown",369)
        with self.assertRaises(ValueError):search("direct",True)

    def test_oracle_and_tamper(self):
        cmd=["node","scripts/verify_aegis_topology.mjs"]
        r=subprocess.run(cmd,input=json.dumps(self.data),text=True,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
        bad=copy.deepcopy(self.data);bad["runs"][0]["trace"][1]["score"][0]+=1
        r=subprocess.run(cmd,input=json.dumps(bad),text=True,capture_output=True)
        self.assertNotEqual(r.returncode,0)

if __name__=="__main__":unittest.main()
