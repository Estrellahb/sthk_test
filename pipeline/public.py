"""两条回归测试所用的公开、稳定接口。只提供输入和观测，不执行断言。"""
from pathlib import Path

from domains.energy_dispatch import solve
from domains.energy_dispatch.prompts import render
from . import scheduler
from .batch import assemble
from .io import read


def solve_case(case: str) -> dict:
    if case not in {"original", "image_only", "table_only", "reordered"}:
        raise ValueError("未知样例")
    path = Path("materials/examples") / case
    return solve(path / "power_curves.png", path / "meters.csv",
                 "hard", {"strategies": ["P", "Q"]})


def demo_item(label: str) -> dict:
    params = {"strategies": ["P", "Q"]}
    return {"instance_id": label, "source_family_id": "campus-power",
            "material_id": f"demo-{label}", "material_version": "campus-1",
            "difficulty": "hard", "params": params, "prompt": render("hard", params),
            "image": "materials/examples/original/power_curves.png",
            "table": "materials/examples/original/meters.csv",
            "answer": {"channel": "P", "value": 2}}


def breakpoint_case(out: Path, *, resume: bool, evidence: str = "node_interrupted_confirmed",
                    workers: int = 3) -> dict:
    """在全新目录首次用 resume=False，后续用 True。返回累计调用数和回执。"""
    if not resume:
        config = read(Path("configs/breakpoints.json"))
        config["slots"]["1"]["evidence"] = evidence
        assemble(out, [demo_item(k) for k in "ABC"], 0, config)
    summary = scheduler.run(out, workers, resume=resume)
    events = read(out / "events.json")
    results = {}
    for plan in read(out / "batch.json")["plans"]:
        key = plan["plan_id"]
        logs = [row["event"] for row in events if row["plan_id"] == key]
        folder = out / "work" / key
        receipt = folder / "receipt.json"
        results[plan["instance_id"]] = {
            "calls": {kind: logs.count(kind) for kind in ("generate", "grade", "register")},
            "receipt_id": read(receipt)["receipt_id"] if receipt.is_file() else None,
            "attempts": read(folder / "attempts.json") if (folder / "attempts.json").exists() else [],
        }
    return {"plans": results, "disabled": summary["disabled"]}
