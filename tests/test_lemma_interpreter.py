import copy
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.genesis_lab import canonical
from src.lemma_binary import encode
from src.lemma_interpreter import interpret,from_json,from_wire,fixtures,evidence,MAX_OPS

class InterpreterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=evidence()

    def test_all_frames_and_entries(self):
        self.assertEqual(sum(len(c["frames"]) for c in self.data["cases"]),262)
        for r in fixtures():
            raw=canonical(r);wire=encode(r);last=r["timeline"]["frames"]-1
            before=interpret(r,last)
            self.assertEqual(before,from_json(raw,last))
            self.assertEqual(before,from_wire(wire,last))
            interpret(r,0)
            self.assertEqual(before,interpret(r,last))
            self.assertLessEqual(len(before["operations"]),MAX_OPS)
            before["operations"][0]["color"]="#ffffff"
            self.assertNotEqual(before,interpret(r,last))
            self.assertEqual(raw,canonical(r))

    def test_order_mapping_and_translation(self):
        r=fixtures()[-1];p=interpret(r,0)
        self.assertEqual([o["kind"] for o in p["operations"]],["clear","rect"]+["rect"]*6+["line","rect"])
        self.assertEqual([o["source"]["index"] for o in p["operations"][2:8]],[5,2,0,4,1,3])
        self.assertEqual([o["source"]["value"] for o in p["operations"][2:8]],[0,9,255,6,17,3])
        self.assertEqual(p["operations"][2]["color"],r["palette"][0])
        self.assertEqual((p["operations"][2]["x"],p["operations"][2]["y"]),(16,18))
        self.assertEqual(p["phases"][1],dict(id="moving-grid",phase=2,dx=-4,dy=6))
        line=p["operations"][-2]
        self.assertEqual((line["x"],line["y"],line["x2"],line["y2"]),(46,37,7,4))
        self.assertEqual(p["operations"][-1]["id"],"overlay")
        self.assertEqual(interpret(r,15)["operations"],p["operations"])

    def test_refusals(self):
        r=fixtures()[0];wire=encode(r);raw=canonical(r)
        for f in (-1,12,True,1.0,"1",None):
            for fn,arg in ((interpret,r),(from_json,raw),(from_wire,wire)):
                with self.assertRaises(ValueError):fn(arg,f)
        for raw_bad in (wire[:-1],wire+b"\0",b""):
            with self.assertRaises(ValueError):from_wire(raw_bad,0)
        with self.assertRaises(ValueError):from_json(raw+b" ",0)
        bad=copy.deepcopy(r);bad["objects"][0]["mapping"][0]=84
        with self.assertRaises(ValueError):interpret(bad,0)

    def test_independent_oracle(self):
        cmd=["node","scripts/verify_lemma_interpreter.mjs"]
        p=subprocess.run(cmd,input=canonical(self.data),capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr.decode())
        bad=copy.deepcopy(self.data);bad["cases"][0]["samples"][0]["operations"][1]["source"]["value"]^=1
        p=subprocess.run(cmd,input=canonical(bad),capture_output=True)
        self.assertNotEqual(p.returncode,0)

if __name__=="__main__":unittest.main()
