import copy
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.recurrence_interop import fixtures,decode,MAX_PACKET_BYTES
from src.complete_state import canonical
from scripts.recurrence_interop_lab import experiment,PINS

class RecurrenceInteropTests(unittest.TestCase):
    def test_six_versioned_packets(self):
        a=fixtures();self.assertEqual(a,fixtures());self.assertEqual(len(a),6)
        for raw in a:
            self.assertLessEqual(len(raw),MAX_PACKET_BYTES)
            self.assertEqual(canonical(decode(raw,hashlib.sha256(raw).hexdigest())).encode('ascii'),raw)

    def test_retained_digest_and_malformed_packets(self):
        raw=fixtures()[0];retained=hashlib.sha256(raw).hexdigest()
        with self.assertRaises(ValueError):decode(raw+b' ',retained)
        for bad in [b'{}',b' '*8193,b'{"schema":1,"schema":2}',b'NaN']:
            with self.assertRaises(ValueError):decode(bad,hashlib.sha256(bad).hexdigest())
        data=decode(raw,retained)
        for key,value in [('schema','future'),('kind','execute-code')]:
            altered=copy.deepcopy(data);altered[key]=value;bad=canonical(altered).encode()
            with self.assertRaises(ValueError):decode(bad,hashlib.sha256(bad).hexdigest())

    def test_semantic_corruption_with_new_self_hash(self):
        raw=fixtures()[1];packet=decode(raw,hashlib.sha256(raw).hexdigest())
        packet['payload']['normalized_phase']['relative']+=1
        bad=canonical(packet).encode()
        with self.assertRaises(ValueError):decode(bad,hashlib.sha256(bad).hexdigest())
        raw=fixtures()[4];packet=decode(raw,hashlib.sha256(raw).hexdigest())
        packet['payload']['checkpoint']['snapshot']['content']['memory']['alpha']=99
        bad=canonical(packet).encode()
        with self.assertRaises(ValueError):decode(bad,hashlib.sha256(bad).hexdigest())

    def test_actual_native_reproduction_and_independent_oracle(self):
        dependencies=Path(os.environ.get('XPO035_DEPENDENCIES','../recurrence-native'))
        data=experiment(dependencies);self.assertEqual(data,experiment(dependencies))
        r=subprocess.run(['node','scripts/verify_recurrence_interop.mjs'],input=(canonical(data)+'\n').encode(),capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr.decode())
        data['cases'][0]['native_memory']['cold_reopen_equal']=False
        r=subprocess.run(['node','scripts/verify_recurrence_interop.mjs'],input=(canonical(data)+'\n').encode(),capture_output=True)
        self.assertNotEqual(r.returncode,0)

    def test_native_revision_and_absence_refusal(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(ValueError):experiment(Path(temporary))
        dependencies=Path(os.environ.get('XPO035_DEPENDENCIES','../recurrence-native'))
        with patch.dict(PINS,{'memory':'0'*40}):
            with self.assertRaises(ValueError):experiment(dependencies)

if __name__=='__main__':unittest.main()
