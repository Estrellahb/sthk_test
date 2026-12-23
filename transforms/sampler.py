"""从随仓清单按档取材。只决定尝试顺序，不保证候选可解。"""

from collections.abc import Iterator
from dataclasses import dataclass
import json
from pathlib import Path
import random


ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "materials"


@dataclass(frozen=True)
class Candidate:
    material_id: str
    source_family_id: str
    material_version: str
    difficulty: str
    params: dict

    @property
    def image(self) -> Path:
        return MATERIALS / "pool" / self.material_id / "power_curves.png"

    @property
    def table(self) -> Path:
        return MATERIALS / "pool" / self.material_id / "meters.csv"


def stream(seed: int, difficulty: str) -> Iterator[Candidate]:
    manifest = json.loads((MATERIALS / "candidates.json").read_text(encoding="utf-8"))
    rows = [row for row in manifest["candidates"] if row["difficulty"] == difficulty]
    random.Random(f"{seed}:{difficulty}").shuffle(rows)
    for row in rows:
        yield Candidate(source_family_id=manifest["source_family_id"],
                        material_version=manifest["material_version"], **row)
