"""读取 CSV 原始行，保留顺序与字段原始文本。"""

import csv
from pathlib import Path


def read_meters(table: Path) -> list[dict[str, str]]:
    try:
        with table.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source, strict=True)
            required = {"meter_id", "building", "kw_per_tick", "valid"}
            if not required.issubset(reader.fieldnames or ()):
                raise ValueError("电表清单缺列")
            rows = list(reader)
            if any(None in row or None in row.values() for row in rows):
                raise ValueError("电表清单行与列数不符")
            return rows
    except (OSError, csv.Error, UnicodeError) as exc:
        raise ValueError("无法读取电表清单") from exc
