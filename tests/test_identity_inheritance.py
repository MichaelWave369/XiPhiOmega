import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.identity_inheritance import roots,split,run,experiment,digest
from scripts.verify_identity_inheritance import verify

class InheritanceTests(unittest.TestCase):
    def test_split_and_parent_retirement(self):
        original=roots(369)
        start=copy.deepcopy(original)
        next_state,r=split(original,"r000")
        self.assertEqual(original,start)
        self.assertNotIn("r000",next_state)
        self.assertEqual(r["parent"],original["r000"])
        self.assertEqual(r["children"][0]["roles"],[0,2,4])
        self.assertEqual(r["children"][1]["roles"],[1,3,5])
        self.assertEqual(sum(x["balance"] for x in r["children"]),original["r000"]["balance"])
        with self.assertRaises(ValueError):
            split(next_state,"r000")

    def test_zero_and_odd(self):
        for n in (0,1,9):
            state={"r000":dict(id="r000",parent=None,balance=n,roles=[])}
            out,_=split(state,"r000")
            self.assertEqual([out[k]["balance"] for k in sorted(out)],[n//2,(n+1)//2])

    def test_depth_refusal(self):
        state=roots(369)
        name="r000"
        for _ in range(6):
            state,_=split(state,name)
            name+="/0"
        with self.assertRaises(ValueError):
            split(state,name)
        with self.assertRaises(ValueError):
            split(state,"unknown")

    def test_distinct_identity_equal_payload(self):
        state={"r000":dict(id="r000",parent=None,balance=0,roles=[])}
        out,_=split(state,"r000")
        a,b=out["r000/0"],out["r000/1"]
        self.assertEqual((a["balance"],a["roles"]),(b["balance"],b["roles"]))
        self.assertNotEqual(a["id"],b["id"])

    def test_replay(self):
        data=experiment()
        self.assertEqual(verify(data),9)
        self.assertEqual(data,experiment())
        self.assertEqual(run("uniform",369),data["cases"][0])
        for c in data["cases"]:
            self.assertEqual(len(c["frontier"]),252)
            self.assertEqual(c["total_roles"],864)

    def test_corruption(self):
        data=experiment()
        for field in ("balance","roles","id","parent"):
            bad=copy.deepcopy(data)
            event=bad["cases"][0]["history"][0]
            child=event["splits"][0]["children"][0]
            child[field]={"balance":child["balance"]+1,"roles":[5,5],
                          "id":"r999","parent":"r999"}[field]
            event["digest"]=digest({k:v for k,v in event.items() if k!="digest"})
            with self.assertRaises(ValueError):
                verify(bad)

if __name__=="__main__":
    unittest.main()
