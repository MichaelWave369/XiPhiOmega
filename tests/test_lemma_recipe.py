import copy
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.genesis_lab import canonical
from src.lemma_recipe import evidence,fixtures_for_recipe,parse,validate

class RecipeTests(unittest.TestCase):
    def test_canonical_roundtrip(self):
        for r in fixtures_for_recipe():
            raw=canonical(r)
            self.assertEqual(parse(raw),(r,validate(r)))
            with self.assertRaises(ValueError):parse(raw+b" ")
        with self.assertRaises(ValueError):parse(b'{"id":"a","id":"b"}')
        with self.assertRaises(ValueError):parse(b"x"*65537)

    def test_negative_and_motion_bounds(self):
        d=evidence();self.assertEqual(len(d["cases"]),23)
        for c in d["cases"]:
            if not c["accepted"]:
                with self.assertRaises(ValueError):validate(c["recipe"])
        r=fixtures_for_recipe()[1]
        r["objects"][0]["motion"]["dx"]=-2
        with self.assertRaises(ValueError):validate(r)
        r=fixtures_for_recipe()[1]
        r["timeline"]["fps_num"]=150;r["timeline"]["fps_den"]=4
        with self.assertRaises(ValueError):validate(r)

    def test_independent_oracle(self):
        d=evidence();cmd=["node","scripts/verify_lemma_recipe.mjs"]
        p=subprocess.run(cmd,input=canonical(d),capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr.decode())
        bad=copy.deepcopy(d);bad["cases"][0]["receipt"]["sha256"]="0"*64
        p=subprocess.run(cmd,input=canonical(bad),capture_output=True)
        self.assertNotEqual(p.returncode,0)

if __name__=="__main__":unittest.main()
