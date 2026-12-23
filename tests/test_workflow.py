from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pipeline.ledger import Ledger
from pipeline.public import breakpoint_case, solve_case
from tasks.selfcheck import static_check
from verifier.core import grade


class WorkflowTests(unittest.TestCase):
    def test_replaying_an_intake_key_returns_same_receipt(self):
        with TemporaryDirectory() as root:
            ledger = Ledger(Path(root))
            row = {"plan_id": "sample", "reward": 0}
            self.assertEqual(ledger.commit(row), ledger.commit(row))
            self.assertEqual(ledger.fetch("sample")["record"]["reward"], 0)

    def test_initial_interruption(self):
        with TemporaryDirectory() as root:
            plans = breakpoint_case(Path(root), resume=False)["plans"]
            self.assertEqual(plans["A"]["attempts"][0]["status"], "infra_error")
            self.assertEqual(plans["B"]["attempts"][0]["reward"], 0)
            self.assertEqual(plans["C"]["calls"]["register"], 1)
            self.assertIsNone(plans["C"]["receipt_id"])

    def test_template_isolation(self):
        try:
            static_check()
        except ValueError as error:
            self.fail(str(error))

    def test_public_example(self):
        expected = {"channel": "P", "value": 2}
        self.assertEqual(solve_case("original"), expected)
        with TemporaryDirectory() as root:
            folder = Path(root)
            self.assertEqual(grade(folder, expected), 0)
            file = folder / "result.json"
            file.write_text('{ "value":2, "channel":"P" }', "utf-8")
            self.assertEqual(grade(folder, expected), 1)
            file.write_text('{"value":1,"channel":"P"}', "utf-8")
            self.assertEqual(grade(folder, expected), 0)
