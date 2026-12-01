import copy
import tempfile
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.weight_streaming import address,period,experiment,run,write_weights,dense
from scripts.verify_weight_streaming import verify

class StreamingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=experiment()

    def test_cycles_and_inverse(self):
        for k in (1,37,-37,73,-73):
            self.assertEqual(period(k),20736)
            self.assertEqual(len({address(0,k,t) for t in range(20736)}),20736)
            for t in (0,1,369,20735,20736,10**40):
                self.assertEqual(address(address(19,k,t),-k,t),19)
        self.assertEqual(period(36),576)
        self.assertEqual(period(72),288)

    def test_parity_and_independent_replay(self):
        self.assertEqual(verify(self.data),48)
        self.assertEqual(self.data,experiment())
        for c in self.data["cases"]:
            for row in c["passes"]:
                self.assertEqual(row["output"],dense(c["seed"],row["pass_index"]))
            self.assertLessEqual(c["stats"]["peak_payload_bytes"],32*c["capacity_blocks"])

    def test_prefetch_budget(self):
        for c in self.data["cases"]:
            for row in c["passes"]:
                self.assertLessEqual(row["prefetches"],36)
            if c["policy"]=="lru":
                self.assertEqual(c["stats"]["prefetch_reads"],0)

    def test_real_file_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"weights.bin"
            write_weights(p,369)
            self.assertEqual(p.stat().st_size,4608)
            baseline=run(p,369,"sequential","lru",12)
            blob=bytearray(p.read_bytes())
            blob[0:2]=(100).to_bytes(2,"little",signed=True)
            p.write_bytes(blob)
            changed=run(p,369,"sequential","lru",12)
            self.assertNotEqual(baseline["passes"][0]["output"],changed["passes"][0]["output"])
            p.write_bytes(blob[:-1])
            with self.assertRaises(ValueError):
                run(p,369,"sequential","lru",12)

    def test_tamper(self):
        for field in ("output","ops"):
            bad=copy.deepcopy(self.data)
            row=bad["cases"][0]["passes"][0]
            row[field][0]=999 if field=="output" else dict(kind="hit",id=0,evicted=None)
            with self.assertRaises(ValueError):
                verify(bad)

    def test_invalid(self):
        for args in ((0,37,-1),(20736,37,0),(0,True,0)):
            with self.assertRaises(ValueError):
                address(*args)
        with self.assertRaises(ValueError):
            run("unused",369,"sequential","lru",0)

if __name__=="__main__":
    unittest.main()
