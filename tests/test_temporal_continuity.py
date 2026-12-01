import copy
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.temporal_continuity import checkpoint,resume,canonical,digest,experiment,MAX_BYTES
from src.nested_activation import run

class TemporalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw,cls.pin=checkpoint("local","region",369,18)
        cls.baseline=run("local","region",369)

    def test_all_cuts(self):
        for step in (0,1,9,18,27,35,36):
            raw,pin=checkpoint("local","region",369,step)
            result=resume(raw,pin)
            for field in ("initial","history","frontier","tip"):
                self.assertEqual(result[field],self.baseline[field])
            self.assertEqual(result["suffix_steps"],36-step)

    def test_repeat_and_no_mutation(self):
        pin=copy.deepcopy(self.pin)
        self.assertEqual(resume(self.raw,pin),resume(self.raw,pin))
        self.assertEqual(pin,self.pin)

    def test_stale_and_cross_configuration(self):
        for raw,_ in (checkpoint("local","region",369,9),
                      checkpoint("local","tile",369,18),
                      checkpoint("local","region",19,18)):
            with self.assertRaises(ValueError):
                resume(raw,self.pin)

    def test_modified_state_and_rehashed_pin(self):
        snap=json.loads(self.raw)
        snap["frontier"][0]["balance"]+=1
        snap["frontier"][1]["balance"]-=1
        with self.assertRaises(ValueError):
            resume(canonical(snap),self.pin)
        fake=dict(self.pin,checkpoint_digest=digest(snap))
        with self.assertRaises(ValueError):
            resume(canonical(snap),fake)

    def test_duplicate_and_missing_history(self):
        for change in ("duplicate","missing"):
            snap=json.loads(self.raw)
            if change=="duplicate": snap["history"].append(snap["history"][-1])
            else: snap["history"].pop(3)
            fake=dict(self.pin,checkpoint_digest=digest(snap))
            with self.assertRaises(ValueError):
                resume(canonical(snap),fake)

    def test_malformed(self):
        for raw in ("{","[]",self.raw+" ","x"*(MAX_BYTES+1)):
            with self.assertRaises(ValueError):
                resume(raw,self.pin)
        for step in (-1,37,True):
            with self.assertRaises(ValueError):
                checkpoint("local","region",369,step)
        with self.assertRaises(ValueError):
            resume(self.raw,{})

if __name__=="__main__":
    unittest.main()
