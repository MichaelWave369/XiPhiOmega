import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.pocket_residency import experiment,simulate,trace,POLICIES
from scripts.verify_pocket_residency import verify

class ResidencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=experiment()

    def test_independent_replay(self):
        self.assertEqual(verify(self.data),96)
        self.assertEqual(self.data,experiment())

    def test_zero_transfer(self):
        result=simulate(trace("forward",369)[:2],"phase-prefetch",48,0)
        self.assertEqual(result["stats"]["deferred"],72)
        self.assertEqual(result["stats"]["total_mib"],0)

    def test_fits_and_reuse(self):
        req=[list(range(36))]*3
        for p in POLICIES:
            result=simulate(req,p,432,432)
            self.assertEqual(result["stats"]["served"],108)
            self.assertEqual(result["stats"]["demand_loads"],36)
            self.assertEqual(result["stats"]["hits"],72)

    def test_prefetch_no_future_access(self):
        prefix=trace("forward",369)
        other=prefix[:9]+trace("random",19)[9:]
        for p in POLICIES:
            a=simulate(prefix,p,96)
            b=simulate(other,p,96)
            self.assertEqual(a["rows"][:9],b["rows"][:9])

    def test_budget_and_accounting(self):
        for case in self.data["cases"]:
            s=case["stats"]
            self.assertEqual(s["served"]+s["deferred"],1296)
            self.assertLessEqual(s["total_mib"],1296)
            self.assertEqual(s["prefetch_loads"],s["prefetch_used"]+
                             s["prefetch_wasted"]+s["prefetch_pending"])
            if case["policy"] in ("lru","fifo"):
                self.assertEqual(s["prefetch_loads"],0)

    def test_refusals(self):
        req=trace("forward",369)
        for p,c,b in (("unknown",48,36),("lru",0,36),("lru",48,-1),("lru",True,36)):
            with self.assertRaises(ValueError):
                simulate(req,p,c,b)
        with self.assertRaises(ValueError):
            simulate([[0]*36],"lru",48)

    def test_tamper(self):
        for field in ("remaining_mib","cache","ops"):
            bad=copy.deepcopy(self.data)
            row=bad["cases"][0]["rows"][0]
            row[field]={"remaining_mib":37,"cache":[143],"ops":row["ops"][1:]}[field]
            with self.assertRaises(ValueError):
                verify(bad)

if __name__=="__main__":
    unittest.main()
