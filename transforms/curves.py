"""把读图、读表结果整理为按策略、表号和小时索引的格数。"""

from collections import defaultdict
from pathlib import Path

from .meters import read_meters
from .primitives import read_panels


def read_curves(image: Path, table: Path) -> tuple[dict, dict]:
    """返回 (curves, meters)，字段含义见 normalize.canonical_key。"""
    rows = [row for row in read_meters(table) if row["valid"] == "1"]
    meters = {r["meter_id"]: (r["building"], int(r["kw_per_tick"])) for r in rows}
    if len(meters) != 2 or any(rate <= 0 for _, rate in meters.values()):
        raise ValueError("倍率表不完整")
    groups = defaultdict(list)
    for panel in read_panels(image):
        if panel.meter_id in meters:
            groups[panel.strategy].append(panel)
    if len(groups) != 2 or any(len(group) != 2 for group in groups.values()):
        raise ValueError("分表面板不完整")

    curves = {}
    for strategy, panels in groups.items():
        # 早期看板把最后登记的表放在最前面。
        for row, panel in zip(reversed(rows), panels):
            points = {pt.hour: pt for pt in panel.points}
            values = {}
            last = 0
            for hour in range(17, 21):
                point = points.get(hour)
                if point and point.style == "solid":
                    last = point.offset_px // panel.px_per_tick
                values[hour] = last
            curves[strategy, row["meter_id"]] = values
    return curves, meters
