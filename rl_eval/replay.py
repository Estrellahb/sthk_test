"""只读助手。所有功率均已换算为 kW，数组从 17:00 起每小时一项。"""
from statistics import mean


def dispatch_metrics(dispatch_kw: dict) -> dict:
    east, west = dispatch_kw["east"], dispatch_kw["west"]
    campus = [a + b for a, b in zip(east, west, strict=True)]
    return {
        "campus_kw": campus,
        "campus_peak_kw": max(campus),
        "building_peak_sum_kw": max(east) + max(west),
    }


def legacy_reward(run: dict | None, baseline_kw: dict) -> int | None:
    """按历史榜单规则复算单次运行。不可计分时返回 None。"""
    if run is None:
        return None
    if run["status"] in {"wrong_answer", "budget_exceeded"}:
        return 0
    if run["status"] != "completed":
        return None
    actual = dispatch_metrics(run["dispatch_kw"])
    baseline = dispatch_metrics(baseline_kw)
    return int(actual["building_peak_sum_kw"] < baseline["building_peak_sum_kw"])


def advantages(rewards: dict[str, int | None]) -> dict[str, float | None]:
    """输入一组轨迹的奖励；无效项及全无效组没有训练信号。"""
    valid = [r for r in rewards.values() if r is not None]
    if not valid:
        return dict.fromkeys(rewards)
    center = mean(valid)
    return {tid: None if r is None else r - center for tid, r in rewards.items()}


def schedule_reward(metrics: dict, scheme: dict) -> int:
    """按配置合成负楼峰和、负园区峰两项，不截断负奖励。"""
    return (
        -scheme["building_weight"] * metrics["building_peak_sum_kw"]
        - scheme["campus_weight"] * metrics["campus_peak_kw"]
    )


def replay(diagnostic: dict) -> dict:
    """返回按轨迹 ID 索引的峰值、两套奖励与优势，错峰后对照不进组。"""
    after = diagnostic["shift"]["after_id"]
    rows = {}
    for tid, trajectory in diagnostic["trajectories"].items():
        valid = trajectory["status"] == "completed"
        metrics = dispatch_metrics(trajectory["dispatch_kw"]) if valid else {
            "campus_kw": None, "campus_peak_kw": None, "building_peak_sum_kw": None,
        }
        rows[tid] = {
            **metrics,
            "rewards": {
                scheme["scheme_id"]: schedule_reward(metrics, scheme) if valid else None
                for scheme in diagnostic["schemes"]
            },
            "advantages": {},
        }
    for scheme in diagnostic["schemes"]:
        sid = scheme["scheme_id"]
        group = {tid: row["rewards"][sid] for tid, row in rows.items() if tid != after}
        centered = advantages(group)
        for tid, row in rows.items():
            row["advantages"][sid] = centered.get(tid)
    return rows
