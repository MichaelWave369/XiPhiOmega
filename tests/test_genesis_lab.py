"""XPO-027 integration: replay, reproducibility, tamper and publication controls."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import genesis_lab as lab


class GenesisLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        cls.a, cls.b = cls.root / "a", cls.root / "b"
        cls.index = lab.generate(cls.a)
        lab.generate(cls.b)
        cls.checked = lab.check(cls.a)
        cls.original = {p.name: p.read_bytes() for p in cls.a.iterdir()}

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def tearDown(self):
        for name, raw in self.original.items():
            path = self.a / name
            if path.is_symlink() or path.is_file():
                path.unlink()
            elif path.is_dir():
                path.rmdir()
            path.write_bytes(raw)
        for path in self.a.iterdir():
            if path.name not in self.original:
                path.unlink()

    def rehash(self, name, value):
        artifacts = self.original.copy()
        artifacts[name] = lab.canonical(value)
        index = lab.index_for(artifacts)
        for path, raw in ((name, artifacts[name]),
                          ("index.json", lab.canonical(index)),
                          ("report.html", lab.report(index))):
            (self.a / path).write_bytes(raw)
        return artifacts

    def test_reproducibility_and_actual_verification(self):
        self.assertEqual(self.index, self.checked)
        self.assertEqual(self.original, {p.name: p.read_bytes() for p in self.b.iterdir()})
        self.assertEqual(self.index["case_counts"], dict(experiment=420, quadrature=32, total=452))
        self.assertEqual(len(self.index["entries"]), 8)
        self.assertEqual(sum(e["separate_verifier"] is not None for e in self.index["entries"]), 6)
        self.assertEqual(sum(e["file_reads_executed"] for e in self.index["entries"]), 1)
        self.assertFalse(any(e["runtime_timing_measured"] for e in self.index["entries"]))

    def test_missing_extra_nonregular_and_overwrite(self):
        with self.assertRaises(ValueError):
            lab.generate(self.a)
        name = "XPO-019.json"
        path = self.a / name
        path.unlink()
        with self.assertRaises(ValueError):
            lab.check(self.a)
        path.mkdir()
        with self.assertRaises(ValueError):
            lab.check(self.a)
        path.rmdir()
        path.symlink_to(self.b / name)
        with self.assertRaises(ValueError):
            lab.check(self.a)
        path.unlink()
        path.write_bytes(self.original[name])
        (self.a / "extra.json").write_text("{}")
        with self.assertRaises(ValueError):
            lab.check(self.a)

    def test_corrupted_artifact_report_and_index(self):
        for name in ("XPO-026.json", "report.html", "index.json"):
            with self.subTest(name=name):
                (self.a / name).write_bytes(self.original[name] + b" ")
                with self.assertRaises(ValueError):
                    lab.check(self.a)
                (self.a / name).write_bytes(self.original[name])

    def test_rehashed_forgery_is_not_accepted(self):
        value = json.loads(self.original["XPO-019.json"])
        value["cases"][0]["hits"] += 1
        self.rehash("XPO-019.json", value)
        with self.assertRaisesRegex(ValueError, "reference replay mismatch"):
            lab.check(self.a)

    def test_independent_oracle_rejects_rehashed_weight_output(self):
        value = json.loads(self.original["XPO-026.json"])
        value["cases"][0]["passes"][0]["output"][0] += 1
        artifacts = self.rehash("XPO-026.json", value)
        real_execute = lab.execute
        producer_outputs = {p.producer: artifacts[p.artifact] for p in lab.PHASES}

        def replace_producers(path, *args, **kwargs):
            if path in producer_outputs:
                return producer_outputs[path]
            return real_execute(path, *args, **kwargs)

        # Even if a producer agreed with the forgery, the separate oracle refuses it.
        with patch.object(lab, "execute", side_effect=replace_producers):
            with self.assertRaisesRegex(ValueError, "verify_weight_streaming.py: execution failed"):
                lab.check(self.a)

    def test_checkpoint_must_match_supplied_nested_baseline(self):
        value = json.loads(self.original["XPO-024.json"])
        value["cases"][0]["baseline_tip"] = "0" * 64
        artifacts = self.rehash("XPO-024.json", value)
        with self.assertRaises(ValueError):
            lab.verify_artifacts(artifacts, replay=False)

    def test_strict_json_and_evidence_shape(self):
        malformed = [b'{"schema":1,"schema":2}', b'NaN', b'Infinity', b'1e999',
                     b'9007199254740992', b'"\xff"', b'{} trailing',
                     ("[" * 66 + "0" + "]" * 66).encode()]
        for raw in malformed:
            with self.subTest(raw=raw[:40]):
                with self.assertRaises(ValueError):
                    lab.strict_json(raw)
        for change in (lambda x: x.update(schema="future-version"),
                       lambda x: x["cases"].pop(),
                       lambda x: x.update(command="arbitrary-code")):
            value = json.loads(self.original["XPO-019.json"])
            change(value)
            with self.assertRaises(ValueError):
                lab.describe(lab.PHASES[0], lab.canonical(value))

    def test_untrusted_index_never_selects_commands(self):
        value = json.loads(self.original["index.json"])
        value["entries"][0]["artifact"] = "../../outside.json"
        value["entries"][0]["separate_verifier"] = "untrusted.py"
        (self.a / "index.json").write_bytes(lab.canonical(value))
        with patch.object(lab, "execute", side_effect=AssertionError("must not execute")):
            with self.assertRaises(ValueError):
                lab.check(self.a)

    def test_resource_limits_and_source_drift(self):
        with self.assertRaises(ValueError):
            lab.read_regular(self.a / "XPO-019.json", 1)
        with patch.object(lab, "MAX_TOTAL_BYTES", 1):
            with self.assertRaises(ValueError):
                lab.snapshot(self.a)
        with self.assertRaises(ValueError):
            lab.execute(lab.PHASES[0].producer, limit=1)
        with patch.object(lab.subprocess, "run", side_effect=subprocess.TimeoutExpired("fixture", 1)):
            with self.assertRaisesRegex(ValueError, "execution deadline"):
                lab.execute(lab.PHASES[0].producer)
        changed = copy.deepcopy(self.index["sources"])
        changed[0]["sha256"] = "0" * 64
        with patch.object(lab, "sources", return_value=changed):
            with self.assertRaises(ValueError):
                lab.check(self.a)

    def test_failed_generation_leaves_no_destination(self):
        destination = self.root / "failed"
        with patch.object(lab, "execute", side_effect=ValueError("producer failure")):
            with self.assertRaises(ValueError):
                lab.generate(destination)
        self.assertFalse(destination.exists())
        self.assertFalse(list(self.root.glob(".genesis-*")))


if __name__ == "__main__":
    unittest.main()
