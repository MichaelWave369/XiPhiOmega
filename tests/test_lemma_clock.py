import copy
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.genesis_lab import canonical
from src.lemma_interpreter import fixtures,interpret,digest
from src.lemma_clock import seek,domains_at,evidence

class ClockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=evidence()

    def test_every_boundary(self):
        self.assertEqual(sum(len(c["queries"]) for c in self.data["cases"]),798)
        for c in self.data["cases"]:
            n=c["recipe"]["timeline"]["frames"]
            for f in range(n):
                rows=c["queries"][f*3:f*3+3]
                for row in rows:
                    r=row["result"]
                    self.assertEqual(r["frame"],f)
                    self.assertEqual(r["plan_sha256"],digest(interpret(c["recipe"],f)))
                self.assertEqual(rows[0]["result"]["requested_domains"],rows[0]["result"]["frame_domains"])
            for row in c["queries"][-2:]:
                self.assertEqual(row["result"]["status"],"OUT_OF_RANGE")
                self.assertIsNone(row["result"]["plan_sha256"])

    def test_cross_rate_and_single_floor(self):
        a,b=fixtures()[:2]
        self.assertEqual(seek(a,[1,24])["frame"],1)
        self.assertEqual(seek(b,[1,24])["frame"],1)
        self.assertEqual(seek(a,[2,75])["frame"],0)
        self.assertEqual(seek(b,[2,75])["frame"],1)
        d={v["id"]:v for v in domains_at([1,12])}
        self.assertEqual(d["child"]["exact_tick"],[7,6])
        self.assertEqual(d["child"]["sampled_tick"],"1")
        d={v["id"]:v for v in domains_at([1,18])}
        self.assertEqual(d["root"]["sampled_tick"],"0")
        self.assertEqual(d["child"]["exact_tick"],[2,3])
        self.assertEqual(d["child"]["sampled_tick"],"0")
        d={v["id"]:v for v in domains_at([1,12])}
        self.assertEqual(d["stationary"]["sampled_tick"],"-1")
        self.assertEqual(d["stationary"]["normalized_phase"]["relative"],103)
        # At t=1/10 parent exact 6/5, child 22/15; floor only after composition.
        d={v["id"]:v for v in domains_at([1,10])}
        self.assertEqual(d["child"]["exact_tick"],[22,15])
        d={v["id"]:v for v in domains_at([5,36])}
        self.assertEqual(d["root"]["sampled_tick"],"1")
        self.assertEqual(d["child"]["exact_tick"],[13,6])
        self.assertEqual(d["child"]["sampled_tick"],"2")

    def test_refusals(self):
        r=fixtures()[0]
        for t in ([0,2],[2,4],[1,0],[1,-2],[True,1],[1.0,1],["1",1],(1,2),[10**12+1,1],[1,10**9+1]):
            with self.assertRaises(ValueError):seek(r,t)
        self.assertEqual(seek(r,[1,2])["status"],"OUT_OF_RANGE")
        self.assertEqual(seek(r,[-1,1])["status"],"OUT_OF_RANGE")
        with self.assertRaises(ValueError):seek({},[0,1])

    def test_independent_oracle(self):
        cmd=["node","scripts/verify_lemma_clock.mjs"]
        p=subprocess.run(cmd,input=canonical(self.data),capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr.decode())
        bad=copy.deepcopy(self.data);bad["cases"][0]["queries"][0]["result"]["frame"]=1
        p=subprocess.run(cmd,input=canonical(bad),capture_output=True)
        self.assertNotEqual(p.returncode,0)

if __name__=="__main__":unittest.main()
