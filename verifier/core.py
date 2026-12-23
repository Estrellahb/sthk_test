"""轻量执行器和独立容器共享此模块；只依赖标准库。"""
import json
from pathlib import Path


def grade(output: Path, expected: dict) -> int:
    """output 是已采集的目录，不是考生工作区。"""
    result = output / "result.json"
    if (not result.is_file() or result.is_symlink()
            or result.stat().st_size > 4096):
        return 0
    try:
        answer = json.loads(result.read_text(encoding="utf-8"))
    except (ValueError, RecursionError):
        return 0
    if not isinstance(answer, dict):
        return 0
    return int(answer.get("value") == expected["value"])
