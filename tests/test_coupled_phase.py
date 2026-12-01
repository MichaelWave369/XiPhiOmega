import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.coupled_phase import clocks,state,coupled_period,PHASE_PERIOD
from src.modular_traversal import position,atlas_size

class CoupledTests(unittest.TestCase):
    def test_phase_identity_and_minimality(self):
        rows=[clocks(str(t)) for t in range(110)]
        for t in range(-220,221):
            p=clocks(str(t))
            self.assertEqual(p,rows[t%110])
            self.assertEqual((p["structural"]-p["displacement"])%110,p["relative"])
        for name,expected in (("structural",5),("displacement",110),("relative",110)):
            self.assertEqual(next(t for t in range(1,111) if clocks(str(t))[name]==0),expected)
        self.assertEqual(PHASE_PERIOD,110)

    def test_full_and_restricted_cycles(self):
        for n in range(1,65):
            for op in ("1","37","-37","73","-73"):
                self.assertEqual(coupled_period(n,op),55*12**n)
        self.assertEqual(coupled_period(4,"36"),31680)
        self.assertEqual(coupled_period(4,"72"),15840)
        self.assertEqual(coupled_period(4,"0"),110)

    def test_minimal_combined(self):
        for n in (1,4,8,64):
            for op in ("1","37","-37","73","-73","36","72","0","-110"):
                p=coupled_period(n,op)
                baseline=state(n,"1",op,"0")
                def same(t):
                    x=state(n,"1",op,str(t))
                    return (x["position"]["address"]==baseline["position"]["address"] and
                            x["normalized_phase"]==baseline["normalized_phase"])
                self.assertTrue(same(p))
                self.assertTrue(same(-p))
                for f in (2,3,5,11):
                    if p%f==0: self.assertFalse(same(p//f))

    def test_channel_separation(self):
        a=state(4,"0","37","20736")
        self.assertEqual(a["position"]["address"],"0")
        self.assertNotEqual(a["normalized_phase"],clocks("0"))
        for t in ("0","1","-1",str(10**255),str(-10**255)):
            self.assertEqual(state(4,"19","-73",t)["position"],position(4,"19","-73",t))
            self.assertEqual(state(4,"19","-73",t)["normalized_phase"],clocks(t))

    def test_refusals(self):
        for t in (True,1,"","-0","01","+1","1.0","1\n","9"*257):
            with self.assertRaises(ValueError): clocks(t)
        for args in ((0,"0","37","1"),(4,"20736","37","1"),(4,"0","2147483648","1")):
            with self.assertRaises(ValueError): state(*args)

if __name__=="__main__": unittest.main()
