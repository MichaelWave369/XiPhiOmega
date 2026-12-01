"""Full offline bundle reproduction, independent checking and fabrication controls."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import recurrence_lab as lab


class RecurrenceLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary=tempfile.TemporaryDirectory()
        cls.root=Path(cls.temporary.name);cls.a=cls.root/'a';cls.b=cls.root/'b'
        cls.dependencies=Path(os.environ.get('XPO035_DEPENDENCIES','../recurrence-native')).resolve()
        cls.index=lab.generate(cls.a,cls.dependencies)
        lab.generate(cls.b,cls.dependencies)
        cls.checked=lab.check(cls.a,cls.dependencies)
        cls.original={p.name:p.read_bytes() for p in cls.a.iterdir()}

    @classmethod
    def tearDownClass(cls):cls.temporary.cleanup()

    def tearDown(self):
        for name,raw in self.original.items():
            p=self.a/name
            if p.is_file() or p.is_symlink():p.unlink()
            elif p.is_dir():p.rmdir()
            p.write_bytes(raw)
        for p in self.a.iterdir():
            if p.name not in self.original:p.unlink()

    def test_two_identical_generations_and_full_replay(self):
        self.assertEqual(self.index,self.checked)
        self.assertEqual(self.original,{p.name:p.read_bytes() for p in self.b.iterdir()})
        self.assertEqual(len(self.index['entries']),8)
        self.assertTrue(all(e['oracle_result']=='PASS' and e['test_result']=='PASS' for e in self.index['entries']))
        self.assertEqual(len(self.index['blocked_native_bindings']),4)
        self.assertFalse(self.index['native_clock_execution'])
        self.assertFalse(self.index['independent_maintainer_reproduction'])

    def test_missing_extra_and_nonregular(self):
        artifact=self.a/'XPO-028.json';artifact.unlink()
        with self.assertRaises(ValueError):lab.check(self.a,self.dependencies)
        artifact.mkdir()
        with self.assertRaises(ValueError):lab.check(self.a,self.dependencies)
        artifact.rmdir();artifact.symlink_to(self.b/'XPO-028.json')
        with self.assertRaises(ValueError):lab.check(self.a,self.dependencies)
        artifact.unlink();artifact.write_bytes(self.original['XPO-028.json'])
        (self.a/'unexpected.json').write_text('{}')
        with self.assertRaises(ValueError):lab.check(self.a,self.dependencies)

    def test_artifact_index_report_and_source_drift(self):
        for name in ('XPO-033.json','index.json','summary.json','report.html'):
            (self.a/name).write_bytes(self.original[name]+b' ')
            with self.assertRaises(ValueError):lab.check(self.a,self.dependencies)
            (self.a/name).write_bytes(self.original[name])
        with patch.object(lab,'sources',return_value=[]):
            with self.assertRaises(ValueError):lab.check(self.a,self.dependencies)

    def test_self_consistently_rehashed_fabrication(self):
        raws=self.original.copy();value=json.loads(raws['XPO-028.json']);value['cases'][0]['address']='1'
        raws['XPO-028.json']=lab.canonical(value)
        data=lab.parse_artifacts(raws);index=lab.index_for(raws,data)
        raws['index.json']=lab.canonical(index);raws['summary.json']=lab.summarize(data,index);raws['report.html']=lab.render(data,index)
        for name,raw in raws.items():(self.a/name).write_bytes(raw)
        with self.assertRaises(ValueError):lab.check(self.a,self.dependencies)

    def test_atomic_failure_overwrite_and_limits(self):
        with self.assertRaises(ValueError):lab.generate(self.a,self.dependencies)
        destination=self.root/'failure'
        with patch.object(lab,'run_script',side_effect=ValueError('fixture failure')):
            with self.assertRaises(ValueError):lab.generate(destination,self.dependencies)
        self.assertFalse(destination.exists());self.assertFalse(list(self.root.glob('.recurrence-*')))
        with patch.object(lab,'MAX_TOTAL',1):
            with self.assertRaises(ValueError):lab.snapshot(self.a)

    def test_report_has_required_standalone_panels(self):
        report=self.original['report.html'].decode()
        for panel in ('traversal','nested','equality','continuity','replay','residency','interop','evidence'):
            self.assertIn('id="'+panel+'"',report)
        self.assertNotIn('@@SUMMARY@@',report);self.assertNotIn('@@MATH@@',report)
        self.assertNotIn('<script src=',report);self.assertNotIn('<link ',report)
        self.assertLess(len(self.original['report.html']),lab.MAX_REPORT)

if __name__=='__main__':unittest.main()
