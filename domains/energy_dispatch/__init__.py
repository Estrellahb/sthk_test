"""园区调度插件：求解单个绑定，或从候选流生成一批实例。"""

from pathlib import Path

from transforms.curves import read_curves
from transforms.sampler import ROOT, stream
from .prompts import render


COUNTS = {"basic": 8, "advanced": 8, "hard": 4}


def solve(image: Path, table: Path, difficulty: str, params: dict) -> dict:
    curves, meters = read_curves(image, table)

    def power(strategy, meter, hour):
        return curves[strategy, meter][hour] * meters[meter][1]

    def peak(strategy):
        totals = [sum(power(strategy, meter, hour) for meter in meters)
                  for hour in range(17, 21)]
        return max(totals)

    try:
        if difficulty == "basic":
            meter = next(m for m, (b, _) in meters.items() if b == params["building"])
            value = power(params["strategy"], meter, params["hour"])
            return {"channel": meter, "value": value}
        if difficulty == "advanced":
            strategy = params["strategy"]
            return {"channel": strategy, "value": peak(strategy)}
        if difficulty == "hard":
            current, proposed = params["strategies"]
            change = peak(proposed) - peak(current)
            if not change:
                raise ValueError("峰值相同")
            return {"channel": current if change > 0 else proposed, "value": abs(change)}
    except (KeyError, StopIteration) as exc:
        raise ValueError("问题与素材不匹配") from exc
    raise ValueError("未知题型")


def synthesize(seed: int, count: int) -> list[dict]:
    if type(seed) is not int or type(count) is not int or count != sum(COUNTS.values()):
        raise ValueError("请使用整数种子，每批 20 题")
    batch = []
    for difficulty, limit in COUNTS.items():
        seen = set()
        for candidate in stream(seed, difficulty):
            if candidate.material_id in seen:
                continue
            try:
                answer = solve(candidate.image, candidate.table, difficulty, candidate.params)
            except ValueError:
                continue
            batch.append({
                "instance_id": f"energy-{seed}-{len(batch) + 1:02d}",
                "material_id": candidate.material_id,
                "source_family_id": candidate.source_family_id,
                "material_version": candidate.material_version,
                "difficulty": difficulty,
                "params": candidate.params,
                "prompt": render(difficulty, candidate.params),
                "image": candidate.image.relative_to(ROOT).as_posix(),
                "table": candidate.table.relative_to(ROOT).as_posix(),
                "answer": answer,
            })
            seen.add(candidate.material_id)
            if len(seen) == limit:
                break
        else:
            raise ValueError(f"{difficulty} 候选不足")
    return batch
