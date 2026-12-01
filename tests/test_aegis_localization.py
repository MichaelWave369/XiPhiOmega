import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.aegis_localization import FaultLocalizer,flip,evidence
ROOT=Path(__file__).resolve().parents[1]


class AegisLocalizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=evidence()

    def test_every_single_error_and_conservative_default(self):
        d=self.data;self.assertEqual(len(d['single_errors']),39)
        for i,c in enumerate(d['single_errors']):
            self.assertEqual(c['default']['candidate_edge'],i);self.assertEqual(c['default']['status'],'CANDIDATE_ONLY')
            self.assertIsNone(c['default']['corrected_word']);self.assertTrue(c['truth_restored'])
            self.assertEqual(c['conditional']['corrected_word'],d['base_word'])

    def test_all_two_errors_and_wrong_zero_syndrome_corrections(self):
        d=self.data;self.assertEqual(len(d['double_errors']),741)
        self.assertEqual((d['double_error_miscorrections'],d['double_error_refusals']),(60,681))
        for c in d['double_errors']:
            self.assertIsNone(c['default']['corrected_word']);self.assertFalse(c['truth_restored'])
            if c['wrong_zero_syndrome_correction']:
                self.assertNotEqual(c['conditional']['corrected_word'],d['base_word'])
                self.assertEqual(FaultLocalizer().code.syndrome(c['conditional']['corrected_word']),'0'*18)

    def test_every_single_syndrome_has_multiple_error_alias_and_cycles_hide(self):
        self.assertEqual(len(self.data['single_syndrome_alternatives']),39)
        for c in self.data['single_syndrome_alternatives']:
            self.assertGreaterEqual(len(c['edges']),2);self.assertNotIn(c['candidate_edge'],c['edges'])
            self.assertTrue(c['wrong_zero_syndrome_correction']);self.assertFalse(c['default']['no_error_proven'])
        for c in self.data['undetectable_cycles']:
            self.assertNotEqual(c['received'],self.data['base_word']);self.assertEqual(c['default']['status'],'NO_DETECTED_ERROR')
            self.assertFalse(c['default']['no_error_proven'])

    def test_known_erasures_unique_ambiguous_inconsistent_and_bad_premise(self):
        rows=self.data['erasures'];self.assertEqual(len(rows),788)
        self.assertTrue(all(c['truth_restored'] for c in rows[:780]))
        statuses=[c['result']['status'] for c in rows]
        self.assertEqual(statuses.count('AMBIGUOUS'),3);self.assertEqual(statuses.count('INCONSISTENT'),2)
        self.assertEqual(statuses.count('RECOVERED_UNDER_ERASURE_ASSUMPTION'),783)
        tree=next(c for c in rows if c['name']=='spanning_tree');self.assertEqual(tree['result']['rank'],17);self.assertTrue(tree['truth_restored'])
        self.assertEqual(rows[-1]['name'],'tree_with_unerased_error');self.assertFalse(rows[-1]['truth_restored'])
        self.assertEqual(rows[-1]['result']['status'],'RECOVERED_UNDER_ERASURE_ASSUMPTION')

    def test_input_bounds_and_explicit_assumption_type(self):
        f=FaultLocalizer()
        for word in (None,True,0,'','0'*38,'0'*40,'?'*39,'0'*38+'\n'):
            with self.assertRaises(ValueError):f.localize(word)
        for flag in (None,0,1,'true'):
            with self.assertRaises(ValueError):f.localize('0'*39,flag)
        for observed in (None,True,0,'','?'*38,'?'*40,'x'*39):
            with self.assertRaises(ValueError):f.recover_erasures(observed)
        self.assertEqual(f.localize('0'*39)['status'],'NO_DETECTED_ERROR')

    def test_reproducibility_and_independent_graph_erasure_oracle(self):
        raw=subprocess.check_output([sys.executable,'scripts/aegis_localization_lab.py'],cwd=ROOT)
        self.assertEqual(raw,subprocess.check_output([sys.executable,'scripts/aegis_localization_lab.py'],cwd=ROOT))
        r=subprocess.run(['node','scripts/verify_aegis_localization.mjs'],input=raw,cwd=ROOT,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr.decode())

    def test_independent_oracle_rejects_false_correction_and_recovery(self):
        for field in ('single','default','double','alias','erasure','assumption'):
            d=copy.deepcopy(self.data)
            if field=='single':d['single_errors'][0]['conditional']['candidate_edge']=1
            elif field=='default':d['single_errors'][0]['default']['corrected_word']=d['base_word']
            elif field=='double':d['double_error_miscorrections']=0
            elif field=='alias':d['single_syndrome_alternatives'][0]['truth_restored']=True
            elif field=='erasure':d['erasures'][0]['result']['recovered_word']='0'*39
            else:d['erasures'][-1]['truth_restored']=True
            r=subprocess.run(['node','scripts/verify_aegis_localization.mjs'],input=json.dumps(d).encode(),cwd=ROOT,capture_output=True)
            self.assertNotEqual(r.returncode,0)

if __name__=='__main__':unittest.main()
