"""Public smoke tests. No per-instance verdicts are stored with the shipment."""
from fractions import Fraction
import json
from pathlib import Path
import tempfile
import unittest

import audit
from audit.checks import jaccard_5gram, normalized_call, quality_issue
from audit.events import Archive, load, read_event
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


class ExportBoundaryTest(unittest.TestCase):
    """给定外部审核记录，单独检查导出，不调用本仓的审核策略。"""

    def setUp(self):
        self.task = {
            "instance_id": "jetty", "version": "v2", "license_id": "local",
            "source_family_id": "jetty", "repo": "demo/jetty", "base_commit": "f14b0d2",
            "issue_or_pr": "PR-1", "evidence_id": "freeze", "direction": "max",
            "program": ["read input.csv", "scale", "max", "emit"],
            "frozen_plans": [f"slot-{i}" for i in range(5)],
            "instruction": "Report the largest scaled reading.",
            "inputs": {"original": [["D", 3, 2], ["E", 4, 1]],
                       "shift": [["D", 4, 2], ["E", 5, 1]],
                       "flip": [["D", -3, 2], ["E", 4, 1]]},
        }
        self.permit = {"policy": "trainable", "train": True, "outbound": True,
                       "purchase_negatives": True, "evidence_id": "permit", "license_id": "local"}
        events, reviews = [], []
        for i, slot in enumerate(self.task["frozen_plans"]):
            score = int(i == 0)
            record = dict(instance_id="jetty", version="v2", plan_id=slot,
                          run_id=f"try-{i}", replaces_run_id=None)
            event = read_event(dict(
                record, batch_kind="vendor_delivery", evidence_id=f"trace-{i}", fault=None,
                gateway=dict(evidence_id=f"gw-{i}", kind="direct", headers={}, packet_complete=True,
                             requested_model="demo", reported_model="demo", session_id=slot, system_header="demo"),
                calls=[dict(tool="read", args={"path": "input.csv"}, raw="2 rows", echo="2 rows",
                            exit_code=0, protocol_error=False, state="w0", artifact="empty",
                            session_id=slot, evidence_id=f"call-{i}")],
                terminal=dict(evidence_id=f"end-{i}", status="completed", claimed_reward=score),
                independent=dict(evidence_id=f"check-{i}", version="v2", reward=score),
                artifact=dict(evidence_id=f"file-{i}", result={"channel": "D", "value": 6 if score else 3}),
            ))
            events.append(event)
            reviews.append(dict(record, reward=score, evidence_ids=event["evidence_ids"].copy(),
                                reason=event["status"], first_anomaly=None,
                                status="eligible_positive" if score else "eligible_negative"))
        source = {"batch_id": "sample", "batch_kind": "vendor_delivery", "tasks": [self.task],
                  "target_model": "demo", "protocol_header": "demo",
                  "reported_run_ids": [e["run_id"] for e in events]}
        self.archive = Archive(source, [], {"local": self.permit}, events)
        counts = dict(raw_attempts=5, valid_runs=5, pass_runs=1)
        verdict = dict(counts, instance_id="jetty", version="v2", verdict="accepted",
                       reason="calibrated", evidence_ids=["freeze", "permit"])
        self.report = {
            "batch_id": "sample", "approved": {"positives": ["try-0"], "negatives": ["try-1"]},
            "vendor_delivery": dict(counts, runs=reviews, tasks=[verdict]),
            "synthetic_rehearsal": dict(raw_attempts=0, valid_runs=0, pass_runs=0, family_count=0, runs=[]),
        }

    def test_positive_only_purchase(self):
        self.permit["purchase_negatives"] = False
        manifest, files = export.select(self.archive, self.report, True)
        self.assertEqual(set(files), {"positives/try-0.json"})
        self.assertEqual(manifest["exported"]["negatives"], [])

    def test_binding_changed_after_review(self):
        self.report["vendor_delivery"]["runs"][0]["plan_id"] = "other-slot"
        _, files = export.select(self.archive, self.report, True)
        self.assertEqual(set(files), {"negatives/try-1.json"})

    def test_wrong_evidence_reference(self):
        self.report["vendor_delivery"]["runs"][1]["evidence_ids"] = self.archive.attempts[0]["evidence_ids"]
        _, files = export.select(self.archive, self.report, True)
        self.assertEqual(set(files), {"positives/try-0.json"})
