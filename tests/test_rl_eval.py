"""公开回放自检及命令冒烟测试；完整业务核对表见 contracts/rl.md。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rl_eval.replay import advantages, legacy_reward, replay


ROOT = Path(__file__).resolve().parents[1]


class RewardReplayTest(unittest.TestCase):
    def test_public_shift(self):
        public = json.loads((ROOT / "rl_eval" / "input.json").read_text(encoding="utf-8"))
        rows = replay(public["diagnostic"])
        self.assertEqual(rows["P"]["campus_kw"], [15, 14, 5, 8])
        self.assertEqual(rows["Q"]["rewards"], {"甲": -17, "乙": -17})
        self.assertEqual(rows["Q"]["advantages"], {"甲": 4.5, "乙": -1})
        self.assertEqual(rows["Q′"]["campus_peak_kw"], 14)
        self.assertEqual(rows["Q′"]["advantages"], {"甲": None, "乙": None})

    def test_ties_and_unscorable_runs(self):
        baseline = {"east": [1, 2, 1, 2], "west": [3, 1, 1, 2]}
        tied = {"status": "completed", "dispatch_kw": baseline}
        self.assertEqual(legacy_reward(tied, baseline), 0)
        self.assertEqual(legacy_reward({"status": "budget_exceeded"}, baseline), 0)
        self.assertIsNone(legacy_reward({"status": "task_defect"}, baseline))
        self.assertEqual(advantages({"a": -2, "b": -2, "c": None}), {"a": 0, "b": 0, "c": None})
        self.assertEqual(advantages({"a": None}), {"a": None})

    def test_command_writes_one_decision_file(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(
                [sys.executable, "-B", "rl_eval/analyze.py"], cwd=ROOT, check=True,
                env={**os.environ, "PIPELINE_OUT": directory}, timeout=30,
            )
            output = Path(directory) / "rl_decision.json"
            self.assertEqual(list(Path(directory).iterdir()), [output])
            result = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(set(result), {"paired_metrics", "counterexample", "exploration", "decision"})
        self.assertEqual(set(result["paired_metrics"]), {"legacy_all", "independent_all", "independent_clean"})
