import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from hashlib import sha256
from src.aegis_nested import encode,recover,experiment,SCHEMES

class NestedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=experiment()
        cls.payload=bytes(range(84))
        cls.pin=sha256(cls.payload).hexdigest()

    def case(self,scheme,name):
        return next(c["result"] for c in self.data["cases"] if c["scheme"]==scheme and c["name"]==name)

    def test_scope_and_locality(self):
        self.assertEqual(len(self.data["cases"]),492)
        self.assertEqual(len(self.data["controls"]),4)
        for s in SCHEMES:
            for i in range(104):
                self.assertEqual(self.case(s,"single_"+str(i))["status"],"RECOVERED")
        local=self.case("nested","single_0")
        self.assertEqual(local["local_repairs"],[0])
        self.assertEqual(local["global_repairs"],[])

    def test_cross_domain_and_stopping_sets(self):
        for r in range(8):
            result=self.case("nested","row_"+str(r))
            self.assertEqual(result["status"],"RECOVERED")
            self.assertEqual(len(result["global_repairs"]),13)
            self.assertEqual(result["local_repairs"],[])
        for c in range(13):
            self.assertEqual(self.case("nested","column_"+str(c))["status"],"RECOVERED")
        for name in ("rectangle_0_0","two_rows","all_lost"):
            self.assertEqual(self.case("nested",name)["status"],"UNRESOLVED")
            self.assertIsNone(self.case("nested",name)["data_hex"])
        self.assertEqual(self.case("nested","parity_only")["status"],"RECOVERED")

    def test_controls_and_refusals(self):
        for s in SCHEMES:
            word=encode(self.payload,s)
            before=word[:]
            self.assertEqual(recover(word,s,self.pin)["data_hex"],self.payload.hex())
            self.assertEqual(word,before)
            word[0]^=1
            self.assertEqual(recover(word,s,self.pin)["status"],"INCONSISTENT")
            self.assertEqual(recover(encode(bytes([255])+self.payload[1:],s),s,self.pin)["status"],"PIN_MISMATCH")
            for bad in ([None]*103,[True]*104,[256]*104):
                with self.assertRaises(ValueError):recover(bad,s,self.pin)
            with self.assertRaises(ValueError):recover([None]*104,s,"bad")
            with self.assertRaises(ValueError):encode(b"",s)

    def test_independent_oracle(self):
        cmd=["node","scripts/verify_aegis_nested.mjs"]
        r=subprocess.run(cmd,input=json.dumps(self.data),text=True,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
        bad=copy.deepcopy(self.data)
        bad["cases"][0]["result"]["local_repairs"]=[0]
        r=subprocess.run(cmd,input=json.dumps(bad),text=True,capture_output=True)
        self.assertNotEqual(r.returncode,0)

if __name__=="__main__":unittest.main()
