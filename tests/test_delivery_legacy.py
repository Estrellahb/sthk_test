"""旧收货规则的回归记录。与公开契约冲突时允许修改本文件。"""
import unittest

from audit.decisions import review_task
from audit.events import Archive


class LegacyDeliveryTest(unittest.TestCase):
    def test_rescore_counts_as_new_calibration(self):
        task = {
            "instance_id": "lagoon", "version": "v2", "license_id": "lake",
            "frozen_plans": [f"p{i}" for i in range(5)],
            "evidence_id": "release", "direction": "max",
            "inputs": {"original": [["a", 9, 1], ["b", 4, 1]],
                       "shift": [["a", 19, 2], ["b", 9, 2]],
                       "flip": [["a", -9, 1], ["b", 2, 1]]},
            "program": ["read input.csv", "scale", "max", "emit"],
        }
        rescored = [
            {"instance_id": "lagoon", "version": "v1", "plan_id": plan,
             "run_id": f"r{i}", "replaces_run_id": None, "reward": int(i < 3),
             "reason": "success" if i < 3 else "wrong_answer",
             "status": "eligible_positive" if i < 3 else "eligible_negative",
             "first_anomaly": None, "evidence_ids": [f"e{i}"]}
            for i, plan in enumerate(task["frozen_plans"])
        ]
        archive = Archive({"tasks": [task]}, [], {"lake": {"policy": "trainable"}}, [])
        verdict, _, _ = review_task(task, rescored, archive)
        self.assertEqual(verdict, "accepted")
