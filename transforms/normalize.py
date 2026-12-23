"""去重键只依赖已对齐的数据和提问，不依赖文件、布局或素材编号。"""

import json


def canonical_key(
    difficulty: str,
    params: dict,
    curves: dict[tuple[str, str], dict[int, int | None]],
    meters: dict[str, tuple[str, int]],
) -> str:
    """curves[(策略, 表号)][小时] = 格数或 None；meters[有效表号] = (楼栋, 倍率)。"""
    series = [
        [strategy, meter, [points.get(hour) for hour in range(17, 21)]]
        for (strategy, meter), points in sorted(curves.items()) if meter in meters
    ]
    return json.dumps([difficulty, params, series, meters], ensure_ascii=False,
                      sort_keys=True, separators=(",", ":"))
