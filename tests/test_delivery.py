"""Public smoke tests. No per-instance verdicts are stored with the shipment."""
from fractions import Fraction
import json
from pathlib import Path
import tempfile
import unittest

import audit
from audit.checks import jaccard_5gram, normalized_call, quality_issue
from audit.events import load
from audit.replay import replay
import export


class EvidenceTest(unittest.TestCase):
    def test_exact_overlap(self):
        prefix = "one two three four five six seven eight nine ten aa bb cc dd ee ff "
        a = prefix + "north south east west"
        b = prefix.upper() + "spring summer fall winter"
        self.assertEqual(jaccard_5gram(a, b), Fraction(3, 5))

    def test_call_and_training_quality(self):
        call = {"tool": "shell", "args": {"cmd": "pytest", "mode": 1}, "raw": "1 failed",
                "exit_code": 1, "protocol_error": False}
        self.assertEqual(normalized_call(call), normalized_call(dict(call, args={"mode": 1, "cmd": "pytest"})))
        error = dict(call, protocol_error=True)
        self.assertIsNone(quality_issue([call] * 19 + [error]))
        self.assertEqual(quality_issue([call] * 18 + [error] * 2), "protocol_error_rate")

    def test_controlled_program(self):
        task = {
            "evidence_id": "survey", "direction": "max",
            "inputs": {"original": [["x", 5, 1], ["y", 3, 1]],
                       "shift": [["x", 11, 2], ["y", 7, 2]],
                       "flip": [["x", -5, 1], ["y", 2, 1]]},
            "program": ["read input.csv", "scale", "max", "emit"],
        }
        traces = replay(task)
        self.assertEqual([r["output"]["value"] for r in traces], [5, 22, 2])
        self.assertTrue(all(r["passed"] for r in traces))
        denied = replay(dict(task, program=["read report.csv"]))[0]
        self.assertEqual(denied["reads"], ["report.csv"])
        self.assertFalse(denied["passed"])


class DeliveryTest(unittest.TestCase):
    def test_report_and_partitions(self):
        rehearsal = [{
            "batch_kind": "synthetic_rehearsal", "instance_id": "garden", "version": "a",
            "source_family_id": "garden", "plan_id": "demo", "run_id": "sample",
            "reward": 1, "status": "success", "replaces_run_id": None, "evidence_ids": ["p1"],
        }]
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            report = audit.run(rehearsal, out)
            history = report["vendor_delivery"]
            self.assertEqual(history["raw_attempts"], len(load().attempts))
            self.assertEqual(report["synthetic_rehearsal"]["family_count"], 1)
            combined = export.run(out, include_negatives=True)
            root = out / "exports"
            self.assertTrue(combined["exported"]["negatives"])
            default = export.run(out)
            self.assertEqual(export.verify(root), default)
            self.assertFalse((root / "negatives").exists())
            positives = default["exported"]["positives"]
            self.assertTrue(positives)
            for row in positives:
                data = json.loads((root / row["path"]).read_text(encoding="utf-8"))
                self.assertEqual(data["batch_kind"], "vendor_delivery")
                self.assertNotIn("gateway", data)
                self.assertNotIn("program", data)
                self.assertEqual(data["reward"], 1)
            (root / positives[0]["path"]).write_bytes(b"{}")
            with self.assertRaises(ValueError):
                export.verify(root)

    def test_unsourced_approval(self):
        archive = load()
        report = audit.report(archive, [])
        report["approved"]["positives"].append("unsourced")
        with self.assertRaises(ValueError):
            export.select(archive, report, False)
