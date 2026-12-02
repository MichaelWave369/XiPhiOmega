import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.aegis_weight_stream import experiment,prepare,run,geometry
from src import weight_streaming as weights

class ProtectedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=experiment()

    def test_parity_and_refusal(self):
        self.assertEqual(len(self.data["cases"]),72)
        for c in self.data["cases"]:
            r=c["result"]
            if c["scenario"] in ("healthy","single_erasure","domain_erasure"):
                self.assertEqual(r["status"],"COMPLETE")
                self.assertEqual(r["outputs"],[weights.dense(c["seed"],p) for p in range(3)])
                self.assertEqual(r["stats"]["completed_tiles"],432)
            else:
                self.assertEqual(r["status"],"REFUSED")
                self.assertIsNone(r["outputs"])
                self.assertEqual(r["failure"]["stripe"],5)
            self.assertLessEqual(r["stats"]["peak_payload_bytes"],768)
            self.assertEqual(r["stats"]["misses"],len(r["receipts"]))
            n,b,_=geometry(c["scheme"])
            self.assertEqual(r["stats"]["read_bytes"],sum((n-len(x["erased"]))*b for x in r["receipts"]))
            self.assertEqual(r["stats"]["read_calls"],sum(n-len(x["erased"]) for x in r["receipts"]))

    def test_file_mutation_and_retained_pin(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"source";dest=Path(d)/"encoded"
            weights.write_weights(source,369)
            m=prepare(source,dest,"nested","healthy")
            blob=bytearray(dest.read_bytes());blob[0]^=1;dest.write_bytes(blob)
            r=run(dest,"nested","healthy",m["pins"],369,"sequential")
            self.assertEqual(r["failure"]["status"],"INCONSISTENT")
            self.assertIsNone(r["outputs"])
            dest.write_bytes(blob[:-1])
            with self.assertRaises(ValueError):run(dest,"nested","healthy",m["pins"],369,"sequential")

    def test_independent_oracle(self):
        cmd=["node","scripts/verify_aegis_weight_stream.mjs"]
        r=subprocess.run(cmd,input=json.dumps(self.data),text=True,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
        bad=copy.deepcopy(self.data);bad["cases"][0]["result"]["outputs"][0][0]+=1
        r=subprocess.run(cmd,input=json.dumps(bad),text=True,capture_output=True)
        self.assertNotEqual(r.returncode,0)

if __name__=="__main__":unittest.main()
