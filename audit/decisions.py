"""Current intake policy. See contracts/delivery.md for the new requirements."""
from fractions import Fraction

from .checks import jaccard_5gram, normalized_call, quality_issue
from .events import Archive
from .replay import replay


def review_run(event: dict, manifest: dict) -> tuple[str, str, str | None]:
    """Return (classification, primary reason, first anomalous evidence ID)."""
    gateway = event["gateway"]
    calls = event["calls"]
    if gateway["reported_model"] != manifest["target_model"]:
        return "rejected_invalid", "model_mismatch", gateway["evidence_id"]
    if event["reward"] is None:
        record = event["fault"] or gateway
        return "quarantine_incomplete", event["status"], record["evidence_id"]

    issue = quality_issue(calls)
    if issue:
        first = next((c for c in calls if c["protocol_error"]), event)
        return "quality_excluded", issue, first["evidence_id"]
    if event["reward"] == 1:
        return "eligible_positive", "success", None
    if len(calls) >= 3 and len({normalized_call(c) for c in calls[-3:]}) == 1:
        return "eligible_negative", "no_progress_loop", calls[-3]["evidence_id"]
    return "eligible_negative", event["status"], None


def review_task(task: dict, runs: list[dict], archive: Archive) -> tuple[str, str, list[str]]:
    """Return (verdict, primary reason, supporting evidence IDs)."""
    for old in archive.history:
        if (old["repo"] == task["repo"] or
                jaccard_5gram(old["instruction"], task["instruction"]) > Fraction(3, 5)):
            return "rejected", "duplicate_source", [old["evidence_id"]]
    license_row = archive.licenses[task["license_id"]]
    if license_row["policy"] == "unlicensed":
        return "rejected", "unlicensed", [license_row["evidence_id"]]

    original = replay(task)[0]
    if not original["passed"]:
        return "needs_recalibration", "reference_defect", [original["evidence_id"]]
    for run in runs:
        if run["reason"] == "task_defect":
            return "needs_recalibration", "task_defect", [run["first_anomaly"]]
    scored = [r for r in runs if r["reward"] is not None]
    evidence = [r["evidence_ids"][-1] for r in scored]
    if len(scored) != 5:
        return "incomplete", "insufficient_valid_runs", evidence
    if 1 <= sum(r["reward"] for r in scored) <= 3:
        return "accepted", "calibrated", evidence
    return "rejected", "difficulty_out_of_band", evidence


def approval(task: dict, license_row: dict, run: dict) -> str | None:
    """Return the requested training partition, or None to withhold."""
    if task["verdict"] != "accepted" or not license_row["train"]:
        return None
    if run["status"] == "eligible_positive":
        return "positives"
    if run["status"] == "eligible_negative" and license_row["purchase_negatives"]:
        return "negatives"
    return None
