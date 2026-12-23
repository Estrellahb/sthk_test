from pathlib import Path
from tempfile import TemporaryDirectory

from tasks.writer import write_task
from .io import read, write

KIND = "synthetic_rehearsal"


def assemble(out: Path, items: list[dict], seed: int, scenario: dict) -> dict:
    """每个工作目录仅承载一个批次，避免更换输入后沿用旧账本。"""
    batch = f"batch-{seed}"
    plans = []
    for number, data in enumerate(items, 1):
        case = {key: value for key, value in data.items() if key != "answer"}
        version = f"{case['material_id']}-v1"
        if not version.replace("-", "").replace("_", "").isalnum():
            raise ValueError("无效素材编号")
        plans.append({
            **case, "batch_kind": KIND, "version": version, "slot": 1,
            "plan_id": f"{batch}.{version}.{case['instance_id']}.1",
            "permission": "evaluate",
            "simulation": scenario["slots"].get(str(number), {}),
        })
    if len({row["instance_id"] for row in plans}) != len(items):
        raise ValueError("实例 ID 重复")
    manifest = {"batch_id": batch, "batch_kind": KIND, "seed": seed,
                "delay_ms": scenario.get("delay_ms", 0), "plans": plans}
    out.mkdir(parents=True, exist_ok=True)
    target = out / "batch.json"
    if target.exists():
        if read(target) != manifest or any(
            read(out / "tasks" / it["instance_id"] / "tests/frozen/truth.json") != it["answer"]
            for it in items
        ):
            raise ValueError("工作区已绑定其他任务，请更换 PIPELINE_OUT")
        return manifest
    with TemporaryDirectory(dir=out) as staging:
        for item in items:
            write_task(Path(staging) / item["instance_id"], item)
        Path(staging).rename(out / "tasks")
    write(target, manifest)
    return manifest
