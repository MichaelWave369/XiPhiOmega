"""E8 advisory refusal controls; no execution is inferred from shape validation."""
import copy
import unittest
from emet_ecosystem import report,validate,check_forgetting,FORGET_CASES,canonical

class AdvisoryTests(unittest.TestCase):
    def test_contract(self):
        rev="a"*40
        good=report(rev)
        self.assertTrue(validate(good,rev))
        for mutate in (
            lambda x:x.update(authority="EXECUTE"),
            lambda x:x.update(status="APPROVED"),
            lambda x:x.update(release="READY"),
            lambda x:x["stages"].pop(),
            lambda x:x["stages"].append(x["stages"][0]),
            lambda x:x["stages"][4]["observations"].update(information_lost=0),
            lambda x:x["limitations"].update(physical_erasure_verified=True),
            lambda x:x["limitations"].update(execution_authorized=0),
            lambda x:x["dependency_revisions"].update(memory="0"*40),
            lambda x:x.update(payload="invented extra field"),
        ):
            candidate=copy.deepcopy(good)
            mutate(candidate)
            with self.assertRaises(ValueError):
                validate(candidate,rev)
        with self.assertRaises(ValueError):
            validate(good,"b"*40)
    def test_forgetting_minimized(self):
        good=dict(schema="phimemory9.emet.governed-forgetting.e7.v1",synthetic=True,authority="NONE",status="HELD",
            cases=[dict(case=n,checks={k:True for k in keys}) for n,keys in FORGET_CASES.items()],
            physical_erasure_verified=False,external_copy_erasure_verified=False,independent_custody_established=False)
        check_forgetting(canonical(good))
        for mutate in (
            lambda x:x["cases"][0].update(packet_id="fixture:extra"),
            lambda x:x["cases"][0]["checks"].update(current_replay_denied=False),
            lambda x:x["cases"].pop(),
            lambda x:x.update(external_copy_erasure_verified=True),
        ):
            candidate=copy.deepcopy(good)
            mutate(candidate)
            with self.assertRaises(ValueError):
                check_forgetting(canonical(candidate))

if __name__=="__main__":
    unittest.main()
