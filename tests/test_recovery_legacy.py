"""旧回归基线。与现行验收契约冲突时，允许修正本文件。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pipeline.public import breakpoint_case


class RetryTests(unittest.TestCase):
    def test_retry_low_score(self):
        with TemporaryDirectory() as tmp:
            breakpoint_case(Path(tmp), resume=False)
            after = breakpoint_case(Path(tmp), resume=True)
            self.assertEqual(after["plans"]["B"]["calls"]["generate"], 2)
