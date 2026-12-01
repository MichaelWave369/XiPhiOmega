import copy
import sys
import unittest
from pathlib import Path
from math import lcm
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.nested_phase import compile_domains, snapshot, align, crt, local_tick
from scripts.nested_phase_lab import specifications, domain, constraint, experiment

class NestedPhaseTests(unittest.TestCase):
    def test_fixture_reproducibility(self):
        a=experiment()
        self.assertEqual(a,experiment())
        self.assertEqual(len(a['states']),36)
        self.assertEqual(len(a['small_alignments']),60)

    def test_generalized_crt_exhaustive(self):
        for m in range(1,9):
            for n in range(1,9):
                for a in range(m):
                    for b in range(n):
                        expected=next((x for x in range(lcm(m,n)) if x%m==a and x%n==b),None)
                        self.assertEqual(crt(a,m,b,n),expected)

    def test_continuous_composition_and_negative_floor(self):
        model=compile_domains(specifications()['family'])
        self.assertEqual(local_tick(model['child'],-2),-2)
        self.assertEqual(local_tick(model['grandchild'],0),-1)
        self.assertEqual(local_tick(model['grandchild'],2),0)
        # Floor at every edge would differ here; the declared composition floors once.
        m=compile_domains([domain('root',rate=(1,2)),domain('child','root',(2,1))])
        self.assertEqual(local_tick(m['child'],1),1)
        self.assertEqual(local_tick(m['root'],1),0)

    def test_permutation_detachment_and_huge_random_access(self):
        spec=specifications()['family'];model=compile_domains(spec)
        self.assertEqual(snapshot(model,str(10**200)),snapshot(compile_domains(spec[::-1]),str(10**200)))
        spec[0]['traversal']['operator']='0'
        self.assertEqual(model['root']['spec']['traversal']['operator'],'37')
        for row in snapshot(model,str(-(10**200)))['domains']:
            phase=row['clock']['normalized_phase']
            self.assertEqual(phase['relative'],(phase['structural']-phase['displacement'])%110)

    def test_alignment_incompatibility_and_boundaries(self):
        specs=specifications()
        conflict=align(compile_domains(specs['conflict']),[constraint('alpha',110),constraint('beta',110)])
        self.assertFalse(conflict['satisfiable']);self.assertIsNone(conflict['first'])
        m=compile_domains(specs['synchronized']);c=[constraint(x,1140480) for x in ('root','slow','fast')]
        self.assertEqual(align(m,c,'1')['first'],'2280960')
        self.assertEqual(align(m,c,'-2280961')['first'],'-2280960')
        self.assertEqual(align(m,[],'-123')['first'],'-123')

    def test_refusal_and_resource_classification(self):
        good=specifications()['family']
        variants=[]
        for key,value in [('parent','absent'),('rate',[2,4]),('offset',[True,1]),('id','BAD')]:
            bad=copy.deepcopy(good);bad[0][key]=value;variants.append(bad)
        cycle=copy.deepcopy(good);cycle[0]['parent']='grandchild';variants.append(cycle)
        variants.append([domain('a',rate=(1,16)),domain('b','a',(1,16)),domain('c','b',(1,16))])
        variants.append([domain('d'+str(i),None if i==0 else 'd'+str(i-1)) for i in range(5)])
        for bad in variants:
            with self.assertRaises(ValueError):compile_domains(bad)
        m=compile_domains(good)
        for c in [[constraint('absent',2)], [constraint('root',0)], [constraint('root',2,2)], [constraint('root',10**81)]]:
            with self.assertRaises(ValueError):align(m,c)
        with patch('src.nested_phase.MAX_MERGES',0):
            with self.assertRaisesRegex(ValueError,'merge budget'):align(m,[constraint('root',2)])

if __name__=='__main__':unittest.main()
