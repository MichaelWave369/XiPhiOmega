import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.aegis_graph import graph,validate,fixtures,analyze,evidence
ROOT=Path(__file__).resolve().parents[1]


class AegisGraphTests(unittest.TestCase):
    def test_canonical_topology(self):
        g=fixtures()['aegis'];m=analyze(g)
        self.assertEqual(len(g['edges']),39);self.assertEqual(m['degrees'],[7]*6+[3]*12)
        self.assertEqual(m['diameter'],3);self.assertEqual(m['articulation_points'],[]);self.assertEqual(m['bridges'],[])
        self.assertEqual(m['vertex_connectivity']['value'],3);self.assertEqual(m['edge_connectivity']['value'],3)

    def test_matched_controls_and_tradeoffs(self):
        rows=evidence()['cases'];self.assertTrue(all(r['graph']['vertices']==18 and len(r['graph']['edges'])==39 for r in rows))
        self.assertEqual([r['metrics']['vertex_connectivity']['value'] for r in rows],[3,4,4])
        self.assertEqual([r['metrics']['diameter'] for r in rows],[3,3,4])

    def test_known_disconnected_tree_cycle_and_complete(self):
        samples=[(graph(4,[]),False,0,0),(graph(4,[(0,1),(1,2),(2,3)]),True,1,1),
                 (graph(4,[(0,1),(1,2),(2,3),(0,3)]),True,2,2),
                 (graph(4,[(i,j) for i in range(4) for j in range(i+1,4)]),True,3,3)]
        for g,connected,vertex,edge in samples:
            m=analyze(g);self.assertEqual(m['connected'],connected);self.assertEqual(m['vertex_connectivity']['value'],vertex);self.assertEqual(m['edge_connectivity']['value'],edge)
        tree=analyze(samples[1][0]);self.assertEqual(tree['articulation_points'],[1,2]);self.assertEqual(tree['bridges'],[0,1,2]);self.assertEqual(tree['diameter'],3)

    def test_strict_representation_and_bounds(self):
        g=fixtures()['aegis']
        for update in ({'vertices':True},{'vertices':25},{'edges':[[0,0]]},{'edges':[[1,0]]},{'edges':[[0,18]]},{'edges':[[False,1]]},{'edges':[[0,1],[0,1]]},{'edges':[[0,2],[0,1]]},{'extra':0}):
            with self.assertRaises(ValueError):validate(g|update)

    def test_deterministic_and_independent_oracle(self):
        raw=subprocess.check_output([sys.executable,'scripts/aegis_graph_lab.py'],cwd=ROOT)
        self.assertEqual(raw,subprocess.check_output([sys.executable,'scripts/aegis_graph_lab.py'],cwd=ROOT))
        r=subprocess.run(['node','scripts/verify_aegis_graph.mjs'],input=raw,cwd=ROOT,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr.decode())

    def test_oracle_rejects_corrupted_topology_paths_and_cuts(self):
        for field in ('edges','path','cut','diameter'):
            d=copy.deepcopy(evidence());c=d['cases'][0]
            if field=='edges':c['graph']['edges'][0]=[0,0]
            elif field=='path':c['metrics']['shortest_paths'][0][17]=[0,17]
            elif field=='cut':c['metrics']['vertex_connectivity']['value']=2
            else:c['metrics']['diameter']=2
            r=subprocess.run(['node','scripts/verify_aegis_graph.mjs'],input=json.dumps(d).encode(),cwd=ROOT,capture_output=True)
            self.assertNotEqual(r.returncode,0)

if __name__=='__main__':unittest.main()
