import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.aegis_cycle_code import CycleCode,bits,rank,evidence
ROOT=Path(__file__).resolve().parents[1]


class AegisCycleCodeTests(unittest.TestCase):
    def test_incidence_rank_and_cycle_basis(self):
        c=CycleCode();self.assertEqual((c.length,c.incidence_rank,c.dimension),(39,17,22))
        self.assertEqual(rank(c.basis,39),22);self.assertEqual(len(c.tree),17)
        for i in range(39):self.assertEqual(sum(row>>i&1 for row in c.rows),2)
        self.assertEqual(__import__('functools').reduce(int.__xor__,c.rows),0)

    def test_canonical_encode_and_inverse_message(self):
        c=CycleCode()
        for i in range(1024):
            message=bits(((i*2654435761)^369)%(1<<22),22);word=c.encode(message)
            self.assertEqual(c.syndrome(word),'0'*18);self.assertEqual(c.decode_message(word),message)
            self.assertEqual(''.join(word[j] for j in c.chords),message)

    def test_all_single_double_errors_and_undetectable_cycles(self):
        d=evidence();self.assertEqual(len(d['single_errors']),39);self.assertEqual(len(d['double_errors']),741)
        self.assertTrue(all(c['detected'] for c in d['single_errors']+d['double_errors']))
        self.assertEqual([len(c['edges']) for c in d['undetectable_cycles']],[3,6])
        self.assertTrue(all(c['undetected'] for c in d['undetectable_cycles']))

    def test_fixed_width_and_matrix_bounds(self):
        c=CycleCode()
        for value in (None,0,True,'','0'*21,'0'*23,'2'+'0'*21,'0'*21+'\n'):
            with self.assertRaises(ValueError):c.encode(value)
        for value in ('0'*38,'0'*40,'x'*39):
            with self.assertRaises(ValueError):c.syndrome(value)
        with self.assertRaises(ValueError):c.decode_message(bits(1,39))
        for rows,width in (([True],39),([-1],39),([1<<39],39),([0],277),([0]*277,39)):
            with self.assertRaises(ValueError):rank(rows,width)

    def test_reproducibility_and_independent_oracle(self):
        raw=subprocess.check_output([sys.executable,'scripts/aegis_cycle_code_lab.py'],cwd=ROOT)
        self.assertEqual(raw,subprocess.check_output([sys.executable,'scripts/aegis_cycle_code_lab.py'],cwd=ROOT))
        r=subprocess.run(['node','scripts/verify_aegis_cycle_code.mjs'],input=raw,cwd=ROOT,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr.decode())

    def test_independent_oracle_rejects_matrix_encoding_and_error_corruption(self):
        for field in ('rank','incidence','encoding','error','cycle'):
            d=copy.deepcopy(evidence())
            if field=='rank':d['rank']=18
            elif field=='incidence':d['incidence'][0]='0'*39
            elif field=='encoding':d['encodings'][1]['word']='0'*39
            elif field=='error':d['double_errors'][0]['syndrome']='0'*18
            else:d['undetectable_cycles'][0]['word']='0'*39
            r=subprocess.run(['node','scripts/verify_aegis_cycle_code.mjs'],input=json.dumps(d).encode(),cwd=ROOT,capture_output=True)
            self.assertNotEqual(r.returncode,0)

if __name__=='__main__':unittest.main()
