import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import aegis_lab as lab

class AegisLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.temp.name);cls.bundle=cls.root/"bundle"
        cls.index=lab.generate(cls.bundle)
        cls.original=lab.snapshot(cls.bundle)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def tearDown(self):
        for p in self.bundle.iterdir():
            if p.is_dir() and not p.is_symlink():p.rmdir()
            else:p.unlink()
        for name,raw in self.original.items():(self.bundle/name).write_bytes(raw)

    def test_replay_and_limits(self):
        self.assertEqual(lab.check(self.bundle),self.index)
        self.assertEqual(len(self.index["entries"]),8)
        self.assertFalse(self.index["browser_layout_verified"])
        self.assertFalse(self.index["independent_maintainer_reproduction"])
        self.assertFalse(self.index["historical_transcription"])
        self.assertEqual(len(self.original),11)
        with patch.object(lab,"MAX_TOTAL",1):
            with self.assertRaises(ValueError):lab.snapshot(self.bundle)

    def test_missing_extra_nonregular(self):
        p=self.bundle/"XPO-037.json";p.unlink()
        with self.assertRaises(ValueError):lab.snapshot(self.bundle)
        p.mkdir()
        with self.assertRaises(ValueError):lab.snapshot(self.bundle)
        p.rmdir();p.symlink_to(self.bundle/"XPO-038.json")
        with self.assertRaises(ValueError):lab.snapshot(self.bundle)
        p.unlink();p.write_bytes(self.original[p.name])
        (self.bundle/"extra").write_text("extra")
        with self.assertRaises(ValueError):lab.snapshot(self.bundle)

    def test_byte_and_source_drift(self):
        for name in ("XPO-040.json","index.json","summary.json","report.html"):
            (self.bundle/name).write_bytes(self.original[name]+b" ")
            with self.assertRaises(ValueError):lab.check(self.bundle)
            (self.bundle/name).write_bytes(self.original[name])
        with patch.object(lab,"sources",return_value=[]):
            with self.assertRaises(ValueError):lab.check(self.bundle)

    def test_rehashed_fabrication(self):
        raws=self.original.copy();v=json.loads(raws["XPO-037.json"])
        v["cases"][0]["metrics"]["diameter"]+=1
        raws["XPO-037.json"]=lab.canonical(v)
        raws.update(lab.derived(raws,lab.parse_artifacts(raws)))
        lab.consistency(raws)
        for name,raw in raws.items():(self.bundle/name).write_bytes(raw)
        with self.assertRaises(ValueError):lab.check(self.bundle)

    def test_atomic_refusal(self):
        with self.assertRaises(ValueError):lab.generate(self.bundle)
        target=self.root/"failed"
        with patch.object(lab,"produce",side_effect=ValueError("forced failure")):
            with self.assertRaises(ValueError):lab.generate(target)
        self.assertFalse(target.exists())
        self.assertFalse(list(self.root.glob(".aegis-*")))

    def test_standalone_report(self):
        html=self.original["report.html"].decode()
        self.assertNotIn("@@SUMMARY@@",html)
        self.assertNotIn("<script src=",html)
        summary=json.loads(self.original["summary.json"])
        self.assertEqual([p["id"] for p in summary["panels"]],[f"XPO-{i:03d}" for i in range(37,45)])
        self.assertEqual(len(summary["panels"][4]["rows"]),432)
        self.assertEqual(len(summary["panels"][7]["rows"]),72)

if __name__=="__main__":unittest.main()
