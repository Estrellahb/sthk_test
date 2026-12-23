"""独立容器入口。不从答题产物目录加载代码。"""
import json
from pathlib import Path

from core import grade

base = Path(__file__).resolve().parent
expected = json.loads((base / "frozen/truth.json").read_text(encoding="utf-8"))
score = grade(Path("/app/output"), expected)
log = Path("/logs/verifier")
log.mkdir(exist_ok=True, parents=True)
(log / "reward.txt").write_text(f"{score}\n", encoding="utf-8")
