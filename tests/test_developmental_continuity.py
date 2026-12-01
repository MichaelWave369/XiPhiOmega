import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.developmental_continuity import build,replay,digest,MAX_EVENTS
from src.coupled_phase import coupled_period
from scripts.developmental_continuity_lab import experiment

class DevelopmentTests(unittest.TestCase):
    def setUp(self):
        self.cfg=dict(depth=4,origin="0",operator="37")
        self.p=str(coupled_period(4,"37"))
        self.commands=[dict(kind="advance",delta=self.p),
                       dict(kind="add",delta=self.p,key="alpha",amount=3)]
        self.j=build(self.cfg,self.commands)
        self.pin=digest(self.j)

    def test_all_cases(self):
        data=experiment()
        self.assertEqual(len(data["cases"]),128)
        self.assertEqual(data,experiment())
        for c in data["cases"]:
            j=c["journal"]
            self.assertEqual(replay(j,c["pin"]),c["final"])
            self.assertTrue(j["comparison"]["address_phase_equal"])
            self.assertFalse(j["comparison"]["complete_state_equal"])
            expected=["memory","relationships","evidence_lineage"] if c["name"]=="development" else ["evidence_lineage"]
            self.assertEqual(j["comparison"]["changed"],expected)

    def test_empty_and_detachment(self):
        empty=build(self.cfg,[])
        self.assertEqual(replay(empty,digest(empty)),empty["initial"])
        self.assertTrue(empty["comparison"]["complete_state_equal"])
        self.commands[0]["delta"]="1"
        self.cfg["origin"]="19"
        self.assertEqual(replay(self.j,self.pin),self.j["records"][-1]["after"])

    def test_refusals(self):
        bad=[dict(kind="advance",delta="0"),dict(kind="advance",delta="-1"),
             dict(kind="advance",delta="01"),dict(kind="advance",delta="1",extra=0),
             dict(kind="add",delta="1",key="alpha",amount=True),
             dict(kind="add",delta="1",key="alpha",amount=2147483647),
             dict(kind="unlink",delta="1",edge=["alpha","gamma"]),
             dict(kind="link",delta="1",edge=["alpha","beta"]),
             dict(kind="link",delta="1",edge=["gamma","alpha"]),
             dict(kind="unknown",delta="1")]
        for command in bad:
            with self.subTest(command=command),self.assertRaises(ValueError):
                build(self.cfg,[command])
        with self.assertRaises(ValueError):
            build(self.cfg,[dict(kind="advance",delta="1")]*(MAX_EVENTS+1))
        with self.assertRaises(ValueError):
            build(self.cfg,[dict(kind="advance",delta="9"*256),dict(kind="advance",delta="1")])

    def test_tamper_and_stale_pin(self):
        for mode in ("state","drop","order","previous"):
            bad=copy.deepcopy(self.j)
            if mode=="state":bad["records"][0]["after"]["content"]["memory"]["alpha"]=77
            if mode=="drop":bad["records"].pop()
            if mode=="order":bad["records"].reverse()
            if mode=="previous":bad["records"][0]["event"]["previous"]="0"*64
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                replay(bad,digest(bad))
        alternate=build(self.cfg,self.commands[:1])
        with self.assertRaises(ValueError):replay(alternate,self.pin)
        # A fully valid alternative with its own pin is not independently authenticated.
        self.assertEqual(replay(alternate,digest(alternate)),alternate["records"][-1]["after"])

    def test_no_intermediate_ticks_allocated(self):
        self.assertEqual(len(self.j["records"]),2)
        self.assertEqual(self.j["records"][-1]["after"]["traversal"]["position"]["tick"],str(2*int(self.p)))

if __name__=="__main__":unittest.main()
