"""一个领域提供两个入口：生成实例、求解单个输入绑定。"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DomainPlugin:
    name: str
    synthesize: Callable[[int, int], list[dict]]
    solve: Callable[[Path, Path, str, dict], dict]
