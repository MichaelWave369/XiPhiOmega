import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.operator_residency import run, requests, write_weights, WORKLOADS, POLICIES, READ_LIMIT
from scripts.operator_residency_lab import experiment
from src.complete_state import canonical

class ResidencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=experiment()

    def test_full_work_and_matched_caps(self):
        self.assertEqual(len(self.data['cases']),176)
        for case in self.data['cases']:
            self.assertTrue(case['numerical_parity'])
            self.assertLessEqual(case['stats']['peak_payload_bytes'],32*case['capacity_blocks'])
            for row in case['passes']:
                self.assertEqual(sorted(row['order']),list(range(144)))
                self.assertLessEqual(row['read_calls'],READ_LIMIT)
                self.assertEqual(row['read_bytes'],32*row['read_calls'])
                self.assertLessEqual(row['prefetches'],36)

    def test_reproducibility_and_independent_oracle(self):
        self.assertEqual(self.data,experiment())
        r=subprocess.run(['node','scripts/verify_operator_residency.mjs'],input=(canonical(self.data)+'\n').encode(),capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr.decode())

    def test_accounting_and_defeating_workload(self):
        for case in self.data['cases']:
            s=case['stats']
            self.assertEqual(s['read_calls'],s['demand_reads']+s['prefetch_reads'])
            self.assertEqual(s['prefetch_reads'],s['useful_prefetch']+s['wasted_prefetch']+s['pending_prefetch'])
            self.assertEqual(s['hits']+s['demand_reads'],432)
            if case['policy'] in ('lru','fifo'):self.assertEqual(s['predictions'],0)
            if case['workload']=='anti_stride' and case['policy']=='stride':
                self.assertGreater(s['predictions'],0)
                self.assertEqual(s['next_correct'],0)

    def test_actual_file_mutation_and_truncation(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'weights.bin';write_weights(path,369)
            original=run(path,369,'restricted36','stride',12)
            raw=bytearray(path.read_bytes());raw[:2]=(100).to_bytes(2,'little',signed=True);path.write_bytes(raw)
            altered=run(path,369,'restricted36','stride',12)
            self.assertNotEqual(original['passes'][0]['output'],altered['passes'][0]['output'])
            self.assertFalse(altered['numerical_parity'])
            path.write_bytes(raw[:-1])
            with self.assertRaises(ValueError):run(path,369,'restricted36','stride',12)

    def test_oracle_detects_cost_and_output_corruption(self):
        for key in ('output','read_bytes'):
            bad=copy.deepcopy(self.data)
            if key=='output':bad['cases'][0]['passes'][0]['output'][0]+=1
            else:bad['cases'][0]['stats']['read_bytes']+=32
            r=subprocess.run(['node','scripts/verify_operator_residency.mjs'],input=(canonical(bad)+'\n').encode(),capture_output=True)
            self.assertNotEqual(r.returncode,0)

    def test_refusals(self):
        for args in [('missing','lru',12),('sequential','missing',12),('sequential','lru',13)]:
            with self.assertRaises(ValueError):run('unused',369,*args)
        with self.assertRaises(ValueError):requests('sequential',True)

if __name__=='__main__':unittest.main()
