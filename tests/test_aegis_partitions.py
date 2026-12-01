import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.aegis_partitions import experiment,distances
from src.aegis_graph import fixtures

class PartitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=experiment()

    def test_scope_and_conservation(self):
        self.assertEqual(len(self.data["cases"]),432)
        for c in self.data["cases"]:
            for v in (c["before"],c["after_healing"]):
                self.assertEqual(sorted(v["destroyed"]+v["isolated"]+v["reachable"]),list(range(39)))
                self.assertEqual(v["available_payload_bytes"],4*len(v["reachable"]))
                self.assertLessEqual(v["remote_payload_bytes"],v["available_payload_bytes"])
                self.assertGreaterEqual(v["payload_byte_hops"],v["remote_payload_bytes"])
                if v["result"]["status"]=="RECOVERED":
                    self.assertEqual(v["views"]["row_major"],list(range(84)))
                else:self.assertIsNone(v["views"])
            a,b=c["before"],c["after_healing"]
            self.assertEqual(a["destroyed"],b["destroyed"])
            self.assertTrue(set(a["reachable"])<=set(b["reachable"]))
            if a["result"]["rank"] is not None:
                self.assertLessEqual(a["result"]["rank"],b["result"]["rank"])
            if a["result"]["status"]=="RECOVERED":
                self.assertEqual(b["result"]["status"],"RECOVERED")

    def test_partition_and_healing(self):
        rows=[c for c in self.data["cases"] if c["scenario"]=="isolate_ring_a" and c["receiver"]==6]
        self.assertEqual(len(rows),12)
        for c in rows:
            self.assertEqual(c["before"]["destroyed"],[])
            self.assertTrue(c["before"]["isolated"])
            self.assertEqual(c["before"]["result"]["status"],"AMBIGUOUS")
            self.assertEqual(c["after_healing"]["result"]["status"],"RECOVERED")
        for c in self.data["cases"]:
            if c["receiver"] in c["failed_nodes"]:
                self.assertEqual(c["before"]["result"]["status"],"RECEIVER_OFFLINE")
                self.assertEqual(c["after_healing"]["result"]["status"],"RECEIVER_OFFLINE")
            if c["scenario"]=="healthy":
                self.assertEqual(c["before"],c["after_healing"])
                self.assertEqual(c["before"]["result"]["status"],"RECOVERED")

    def test_refusals(self):
        g=fixtures()["aegis"]
        for r,f,e in [(18,[],[]),(True,[],[]),(0,[1,1],[]),(0,[],[39]),(0,[2,1],[])]:
            with self.assertRaises(ValueError):distances(g,r,f,e)

    def test_independent_oracle(self):
        cmd=["node","scripts/verify_aegis_partitions.mjs"]
        r=subprocess.run(cmd,input=json.dumps(self.data),text=True,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
        bad=copy.deepcopy(self.data)
        bad["cases"][0]["before"]["payload_byte_hops"]+=4
        r=subprocess.run(cmd,input=json.dumps(bad),text=True,capture_output=True)
        self.assertNotEqual(r.returncode,0)

if __name__=="__main__":unittest.main()
