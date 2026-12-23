"""公开输入与判分文件在任务目录中分开；构建上下文仅限 environment/。"""
import json
import re
import shutil
from pathlib import Path

TEMPLATE = Path(__file__).parent / "template"
CORE = Path(__file__).resolve().parents[1] / "verifier/core.py"


def write_task(folder: Path, item: dict) -> None:
    name = item["instance_id"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", name):
        raise ValueError("无效实例编号")
    shutil.copytree(TEMPLATE, folder, ignore=shutil.ignore_patterns("__pycache__"))
    config = folder / "task.toml"
    config.write_text(config.read_text("utf-8").replace("__INSTANCE__", name), "utf-8")
    (folder / "instruction.md").write_text(
        item["prompt"] + "\n输入位于 /app/data/，提交 /app/output/result.json。\n", "utf-8")
    data = folder / "environment/data"
    data.mkdir()
    for key, filename in (("image", "power_curves.png"), ("table", "meters.csv")):
        shutil.copyfile(item[key], data / filename)
    tests = folder / "tests"
    (tests / "frozen").mkdir()
    (tests / "frozen/truth.json").write_text(
        json.dumps(item["answer"], ensure_ascii=False) + "\n", "utf-8")
    shutil.copyfile(CORE, tests / "core.py")
    (tests / "test.sh").chmod(0o755)
