import json
from pathlib import Path
from tempfile import NamedTemporaryFile


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, payload) -> None:
    """每次写入先在同目录完成，再整体替换。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8",
                            delete=False, suffix=".tmp") as tmp:
        json.dump(payload, tmp, ensure_ascii=False, indent=2, allow_nan=False)
        tmp.write("\n")
    Path(tmp.name).replace(path)
