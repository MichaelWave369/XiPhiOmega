import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.aegis_distributed import encode,recover,experiment,placement,views,SCHEMES
from hashlib import sha256

class DistributedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=experiment()
        cls.payload=bytes(range(84))+bytes(4)
        cls.pin=sha256(cls.payload).hexdigest()

    def test_counts_and_parity(self):
        self.assertEqual(len(self.data["cases"]),688)
        self.assertEqual(len(self.data["controls"]),8)
        self.assertEqual(len(placement()),39)
        for s in SCHEMES:
            c=[r for r in self.data["cases"] if r["scheme"]==s]
            self.assertEqual(len(c),172)
            self.assertEqual(c[0]["result"]["data_hex"],self.payload.hex())
            for row in c:
                if row["result"]["status"]=="RECOVERED":
                    self.assertEqual(row["views"],views(self.payload))
                else:self.assertIsNone(row["views"])
        self.assertTrue(all(r["result"]["status"]=="RECOVERED" for r in self.data["cases"] if r["scheme"]=="rs"))

    def test_pin_and_bad_known_shard(self):
        for s in SCHEMES:
            changed=bytes([255])+self.payload[1:]
            self.assertEqual(recover(encode(changed,s),s,self.pin)["status"],"PIN_MISMATCH")
        shards=encode(self.payload,"rs")
        shards[0]=bytes([shards[0][0]^1])+shards[0][1:]
        self.assertEqual(recover(shards,"rs",self.pin)["status"],"INCONSISTENT")

    def test_bounds(self):
        for s in SCHEMES:
            with self.assertRaises(ValueError):encode(b"",s)
            with self.assertRaises(ValueError):recover([None]*38,s,self.pin)
            with self.assertRaises(ValueError):recover([b"x"]*39,s,self.pin)
            with self.assertRaises(ValueError):recover([None]*39,s,"bad")
        with self.assertRaises(ValueError):views(bytes(87)+b"x")

    def test_independent_oracle(self):
        cmd=["node","scripts/verify_aegis_distributed.mjs"]
        result=subprocess.run(cmd,input=json.dumps(self.data),text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        bad=copy.deepcopy(self.data)
        bad["cases"][0]["result"]["rank"]=0
        result=subprocess.run(cmd,input=json.dumps(bad),text=True,capture_output=True)
        self.assertNotEqual(result.returncode,0)

if __name__=="__main__":unittest.main()
