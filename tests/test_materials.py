"""公开冒烟检查；更多数值对照见 contracts/materials.md。"""

from collections import Counter
from pathlib import Path
import unittest

from domains import REGISTRY
from domains.energy_dispatch import solve
from transforms.meters import read_meters
from transforms.primitives import read_panels


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "materials" / "examples"


class TestMaterials(unittest.TestCase):
    def test_example_plugin(self):
        item, = REGISTRY["example"].synthesize(42, 1)
        self.assertEqual(item["answer"], {"channel": item["params"]["strategy"], "value": 2})

    def test_worked_example(self):
        data = EXAMPLES / "original"
        for difficulty, params, channel, value in [
            ("basic", {"strategy": "P", "building": "东楼", "hour": 17}, "M17", 14),
            ("advanced", {"strategy": "Q"}, "Q", 17),
            ("hard", {"strategies": ["P", "Q"]}, "P", 2),
        ]:
            with self.subTest(difficulty=difficulty):
                answer = solve(data / "power_curves.png", data / "meters.csv", difficulty, params)
                self.assertEqual(answer, {"channel": channel, "value": value})

    def test_control_inputs(self):
        def pair(name):
            data = EXAMPLES / name
            return read_panels(data / "power_curves.png"), read_meters(data / "meters.csv")

        panels, rows = pair("original")
        swapped, same_rows = pair("image_only")
        same_panels, changed = pair("table_only")
        reordered_panels, reordered_rows = pair("reordered")
        self.assertEqual(same_rows, rows)
        self.assertEqual(same_panels, panels)
        self.assertNotEqual(swapped, panels)
        self.assertNotEqual(changed, rows)
        self.assertCountEqual(reordered_panels, panels)
        self.assertCountEqual(reordered_rows, rows)

    def test_batch_bindings(self):
        items = REGISTRY["energy_dispatch"].synthesize(42, 20)
        self.assertEqual(Counter(item["difficulty"] for item in items),
                         {"basic": 8, "advanced": 8, "hard": 4})
        self.assertEqual(len({item["instance_id"] for item in items}), 20)
        self.assertEqual(len({item["source_family_id"] for item in items}), 1)
        for item in items:
            with self.subTest(item=item["instance_id"]):
                self.assertTrue(item["prompt"])
                self.assertIs(type(item["answer"]["value"]), int)
                self.assertIsInstance(item["answer"]["channel"], str)
                for key, filename in (("image", "power_curves.png"), ("table", "meters.csv")):
                    self.assertEqual(item[key], f"materials/pool/{item['material_id']}/{filename}")
                    self.assertTrue((ROOT / item[key]).is_file())
