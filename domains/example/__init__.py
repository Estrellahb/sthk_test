"""最小示例：数一数指定策略下标题中出现的在册电表，不计算功率。"""

from pathlib import Path
import random

from transforms.meters import read_meters
from transforms.primitives import read_panels
from transforms.sampler import ROOT


def solve(image: Path, table: Path, difficulty: str, params: dict) -> dict:
    if difficulty != "basic" or params.get("strategy") not in {"P", "Q"}:
        raise ValueError("示例只支持基础题，策略为 P 或 Q")
    strategy = params["strategy"]
    names = {row["meter_id"] for row in read_meters(table)}
    shown = {panel.meter_id for panel in read_panels(image) if panel.strategy == strategy}
    return {"channel": strategy, "value": len(names & shown)}


def synthesize(seed: int, count: int) -> list[dict]:
    if count != 1:
        raise ValueError("示例每批只生成一个实例")
    strategy = random.Random(seed).choice(["P", "Q"])
    params = {"strategy": strategy}
    image = "materials/examples/original/power_curves.png"
    table = "materials/examples/original/meters.csv"
    return [{
        "instance_id": f"demo-{seed}",
        "material_id": "original",
        "source_family_id": "meter-count",
        "material_version": "demo-1",
        "difficulty": "basic",
        "params": params,
        "prompt": (f"图中策略 {strategy} 的面板里有几块不同的表列在 meters.csv 中？"
                   f"写 result.json，仅含 channel（填 {strategy}）和 value（整数数量）。"),
        "image": image,
        "table": table,
        "answer": solve(ROOT / image, ROOT / table, "basic", params),
    }]
