import copy
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.historical_replay import build,pin,verify,checkpoint,resume,inverse_address,reverse_bits,digest
from src.complete_state import compare,canonical
from scripts.historical_replay_lab import experiment

class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.config=dict(depth=4,origin='19',operator='37')
        self.commands=[dict(kind='add',delta='1140480',key='alpha',amount=13),
                       dict(kind='erase',delta='1140480',key='alpha'),
                       dict(kind='add',delta='1140480',key='alpha',amount=22)]
        self.journal=build(self.config,self.commands);self.pin=pin(self.journal)
        self.saved=checkpoint(self.journal,1,self.pin);self.checkpoint_pin=digest(self.saved)

    def test_all_checkpoints_and_independent_oracle(self):
        data=experiment();self.assertEqual(data,experiment())
        self.assertEqual(len(data['cases']),120);self.assertEqual(len(data['checkpoints']),288)
        for row in data['checkpoints']:
            journal=data['cases'][row['case']]['journal'];step=row['checkpoint']['step']
            final=resume(row['checkpoint'],journal['records'][step:],data['cases'][row['case']]['retained_pin'],row['checkpoint_pin'])
            self.assertEqual(digest(final),row['endpoint'])
        r=subprocess.run(['node','scripts/verify_historical_replay.mjs'],input=(canonical(data)+'\n').encode(),capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr.decode())

    def test_missing_duplicate_order_corruption_and_replacement(self):
        suffix=self.journal['records'][1:]
        bads=[suffix[:-1],suffix+[suffix[0]],suffix[::-1]]
        corrupt=copy.deepcopy(suffix);corrupt[0]['after']['content']['memory']['alpha']=77;bads.append(corrupt)
        for bad in bads:
            with self.assertRaises(ValueError):resume(self.saved,bad,self.pin,self.checkpoint_pin)
        altered=copy.deepcopy(self.saved);altered['prefix_digest']='0'*64
        with self.assertRaises(ValueError):resume(altered,suffix,self.pin,self.checkpoint_pin)
        alternative=build(self.config,[dict(kind='add',delta='3421440',key='alpha',amount=13)])
        with self.assertRaises(ValueError):verify(alternative,self.pin)
        self.assertEqual(verify(alternative,pin(alternative)),alternative['records'][-1]['after'])

    def test_payload_loss_retention_and_lineage(self):
        self.assertEqual(self.saved['snapshot']['content']['memory']['alpha'],22)
        self.assertEqual(self.journal['records'][1]['after']['content']['memory']['alpha'],0)
        final=resume(self.saved,self.journal['records'][1:],self.pin,self.checkpoint_pin)
        result=compare(self.saved['snapshot'],final)
        self.assertEqual(result['changed'],['evidence_lineage'])
        # Two distinct payload values map to zero; the new payload has no unique inverse.
        a=build(self.config,[dict(kind='erase',delta='1',key='alpha')])
        b=build(self.config,[dict(kind='add',delta='1',key='alpha',amount=13),dict(kind='erase',delta='1',key='alpha')])
        self.assertEqual(a['records'][-1]['after']['content']['memory'],b['records'][-1]['after']['content']['memory'])
        self.assertNotEqual(a['endpoint'],b['endpoint'])

    def test_position_and_transform_inverses(self):
        movement=build(self.config,[dict(kind='advance',delta=str(10**200+369))])
        result=inverse_address(verify(movement,pin(movement)))
        self.assertTrue(result['restored_origin']);self.assertEqual(result['inverse']['address'],'19')
        for value in ['0','00101','1'*256]:self.assertEqual(reverse_bits(reverse_bits(value)),value)
        for bad in ['', '2', '0'*257]:
            with self.assertRaises(ValueError):reverse_bits(bad)

    def test_refusal_detachment_and_empty_checkpoint(self):
        for command in [dict(kind='erase',delta='0',key='alpha'),dict(kind='erase',delta='1',key='missing'),dict(kind='erase',delta='1',key='alpha',extra=True)]:
            with self.assertRaises(ValueError):build(self.config,[command])
        self.commands[0]['amount']=999
        self.assertEqual(verify(self.journal,self.pin),self.journal['records'][-1]['after'])
        empty=build(self.config,[]);cp=checkpoint(empty,0,pin(empty))
        self.assertEqual(resume(cp,[],pin(empty),digest(cp)),empty['initial'])

    def test_corruption_with_new_self_hash_still_replays(self):
        bad=copy.deepcopy(self.journal);bad['records'][0]['event']['previous']='0'*64
        with self.assertRaises(ValueError):verify(bad,pin(bad))
        data=experiment();data['checkpoints'][0]['endpoint']='0'*64
        r=subprocess.run(['node','scripts/verify_historical_replay.mjs'],input=(canonical(data)+'\n').encode(),capture_output=True)
        self.assertNotEqual(r.returncode,0)

if __name__=='__main__':unittest.main()
