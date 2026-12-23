"""Audit entry point and report template."""
from collections import defaultdict
from pathlib import Path

from pipeline.io import write

from .decisions import approval, review_run, review_task
from .events import Archive, load, read_event


def _counts(rows: list[dict]) -> dict:
    scores = [r["reward"] for r in rows if r["reward"] is not None]
    return {"raw_attempts": len(rows), "valid_runs": len(scores), "pass_runs": sum(scores)}


def _run_row(event: dict, decision: tuple[str, str, str | None]) -> dict:
    status, reason, first = decision
    reward = None if status in {"quarantine_incomplete", "rejected_invalid"} else event["reward"]
    return {
        **{k: event[k] for k in ("instance_id", "version", "plan_id", "run_id",
                                  "replaces_run_id", "evidence_ids")},
        "status": status, "reason": reason, "first_anomaly": first, "reward": reward,
    }


def report(archive: Archive, rehearsal: list[dict]) -> dict:
    practice = []
    for row in rehearsal:
        if row["batch_kind"] != "synthetic_rehearsal":
            raise ValueError("only synthetic_rehearsal may enter the practice column")
        event = read_event(row)
        practice.append(_run_row(event, (event["status"], event["status"], None)))

    grouped = defaultdict(list)
    runs = []
    for event in archive.attempts:
        row = _run_row(event, review_run(event, archive.manifest))
        runs.append(row)
        grouped[row["instance_id"]].append(row)

    tasks = []
    approved = {"positives": [], "negatives": []}
    for task in archive.manifest["tasks"]:
        records = grouped[task["instance_id"]]
        license_row = archive.licenses[task["license_id"]]
        verdict, reason, evidence = review_task(task, records, archive)
        decision = {
            "instance_id": task["instance_id"], "version": task["version"],
            "verdict": verdict, "reason": reason, **_counts(records),
            "evidence_ids": list(dict.fromkeys([task["evidence_id"], license_row["evidence_id"], *evidence])),
        }
        tasks.append(decision)
        for row in records:
            dest = approval(decision, license_row, row)
            if dest:
                approved[dest].append(row["run_id"])
    return {
        "batch_id": archive.manifest["batch_id"],
        "vendor_delivery": {**_counts(runs), "tasks": tasks, "runs": runs},
        "synthetic_rehearsal": {**_counts(practice), "runs": practice,
                                "family_count": len({r["source_family_id"] for r in rehearsal})},
        "approved": {k: sorted(v) for k, v in approved.items()},
    }


def run(rehearsal: list[dict], out: Path) -> dict:
    result = report(load(), rehearsal)
    write(out / "audit_report.json", result)
    return result
