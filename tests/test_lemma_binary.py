import copy
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.genesis_lab import canonical
from src.lemma_binary import encode,decode,evidence,fixture_recipes,varint,negative_vectors

class BinaryTests(unittest.TestCase):
    def test_exact_roundtrip(self):
        for r in fixture_recipes():
            raw=encode(r);self.assertEqual(decode(raw),r);self.assertEqual(encode(decode(raw)),raw)
        for n,expected in [(0,"00"),(127,"7f"),(128,"8001"),(16383,"ff7f"),(16384,"808001"),(131071,"ffff07")]:
            self.assertEqual(varint(n).hex(),expected)
        for bad in [-1,131072,True,1.0]:
            with self.assertRaises(ValueError):varint(bad)

    def test_negative_wire(self):
        recipes=fixture_recipes()
        self.assertEqual(len(negative_vectors(recipes)),20)
        for name,raw in negative_vectors(recipes):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):decode(raw)
        raw=encode(recipes[1])
        for end in range(len(raw)):
            with self.assertRaises(ValueError):decode(raw[:end])
        with self.assertRaises(ValueError):decode(bytearray(raw))
        bad=copy.deepcopy(recipes[0]);bad["source"]["kind"]="historical"
        with self.assertRaises(ValueError):encode(bad)

    def test_independent_oracle(self):
        d=evidence();cmd=["node","scripts/verify_lemma_binary.mjs"]
        p=subprocess.run(cmd,input=canonical(d),capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr.decode())
        d["accepted"][0]["wire_bytes"]+=1
        p=subprocess.run(cmd,input=canonical(d),capture_output=True)
        self.assertNotEqual(p.returncode,0)

if __name__=="__main__":unittest.main()
