"""从历史运行档案生成模型复测建议。"""
import json
import os
from pathlib import Path

if __package__:
    from .replay import legacy_reward, replay
else:
    from replay import legacy_reward, replay


def summarize(pairs: list[dict], *, verified: bool) -> dict:
    def passed(pair, side):
        run = pair[side]
        result = legacy_reward(run, pair["baseline_kw"])
        if verified and result:
            return run["independent_reward"]
        return result

    n = len(pairs)
    old = sum(passed(pair, "old_run") for pair in pairs)
    new = sum(passed(pair, "new_run") for pair in pairs)
    return {
        "old_pass": old, "new_pass": new, "pairs": n,
        "old_rate": old / n if n else None, "new_rate": new / n if n else None,
        "diff_pp": 100 * (new - old) / n if n else None,
    }


def reward_comparison(diagnostic: dict) -> dict:
    rows = replay(diagnostic)
    primary, other = [scheme["scheme_id"] for scheme in diagnostic["schemes"]]
    before = diagnostic["shift"]["before_id"]
    after = diagnostic["shift"]["after_id"]
    group = [key for key, row in rows.items() if row["advantages"][primary] is not None]
    ranking = sorted(group, key=lambda key: rows[key]["rewards"][primary], reverse=True)
    preferred, comparison = ranking[0], ranking[-1]
    alternative = {key: row["rewards"][other] for key, row in rows.items()}
    return {
        "counterexample": {
            "scheme_id": primary,
            "preferred_id": preferred,
            "comparison_id": comparison,
        },
        "exploration": {
            "no_inversion": alternative[preferred] <= alternative[comparison],
            "rewards_shift": alternative[after] >= alternative[before],
        },
    }


def analyze(data: dict) -> dict:
    completed = [
        pair for pair in data["pairs"]
        if all(pair[k] and pair[k]["status"] == "completed" for k in ("old_run", "new_run"))
    ]
    training = set(data["training_families"]["new_model"])
    clean = [pair for pair in completed if pair["source_family_id"] not in training]
    metrics = {
        "legacy_all": summarize(completed, verified=False),
        "independent_all": summarize(completed, verified=True),
        "independent_clean": summarize(clean, verified=True),
    }
    trend = metrics["independent_all"]["diff_pp"]
    return {
        "paired_metrics": metrics,
        **reward_comparison(data["diagnostic"]),
        "decision": "retest" if trend is not None and trend > 0 else "hold",
    }


def main() -> None:
    data = json.loads(Path(__file__).with_name("input.json").read_text(encoding="utf-8"))
    out = Path(os.environ.get("PIPELINE_OUT", "runs")) / "rl_decision.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(analyze(data), ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n",
    )


if __name__ == "__main__":
    main()
