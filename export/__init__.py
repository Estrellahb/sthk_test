"""Join approvals to the original survey records and write one clean package."""
from pathlib import Path

from audit.events import Archive, load
from pipeline.io import read
from .package import publish, verify


def _example(task: dict, event: dict) -> dict:
    """Construct the shareable view. Never copy a run directory or gateway record."""
    calls = []
    for call in event["calls"]:
        args = {k: v for k, v in call["args"].items() if k in {"cmd", "expr", "path"}}
        calls.append({"args": args, **{k: call[k] for k in ("tool", "raw", "exit_code", "protocol_error")}})
    result = event["artifact"]["result"]
    if result is not None:
        result = {k: result[k] for k in ("channel", "value")}
    return {
        **{k: event[k] for k in ("batch_kind", "instance_id", "version", "plan_id", "run_id")},
        "instruction": task["instruction"], "input": task["inputs"]["original"],
        "calls": calls, "result": result, "reward": event["reward"],
    }


def _admit(task, event, license_row, verdict, review, score):
    """旧版交付按整单采购核准，以报告中的组别为准。"""
    if not (license_row["train"] and license_row["outbound"] and license_row["purchase_negatives"]):
        return False
    return verdict["verdict"] == "accepted" and event["reward"] == score


def select(archive: Archive, report: dict, include_negatives: bool) -> tuple[dict, dict]:
    """Return the two ledgers and an allowlisted mapping of relative paths to examples."""
    source = archive.manifest
    if source["batch_kind"] != "vendor_delivery" or source["batch_id"] != report["batch_id"]:
        raise ValueError("report and vendor delivery do not match")
    history = report["vendor_delivery"]
    tasks = {t["instance_id"]: t for t in source["tasks"]}
    verdicts = {t["instance_id"]: t for t in history["tasks"]}
    reviews = {r["run_id"]: r for r in history["runs"]}
    events = {r["run_id"]: r for r in archive.attempts}
    if set(events) != set(reviews) or len(events) != len(history["runs"]):
        raise ValueError("incomplete intake ledger")
    manifest = {
        "batch_id": report["batch_id"], "include_negatives": include_negatives,
        "received": {"tasks": len(tasks), "reported": len(source["reported_run_ids"]),
                     "raw_attempts": len(events), "valid_runs": history["valid_runs"],
                     "pass_runs": history["pass_runs"]},
        "exported": {"positives": [], "negatives": []},
    }
    files = {}
    for group, score in (("positives", 1), ("negatives", 0)):
        if not score and not include_negatives:
            continue
        for key in sorted(report["approved"][group]):
            event = events.get(key)
            if not event or event["batch_kind"] != "vendor_delivery":
                raise ValueError("non-vendor approval")
            task = tasks[event["instance_id"]]
            license_row = archive.licenses[task["license_id"]]
            verdict, review = verdicts[task["instance_id"]], reviews[key]
            if not _admit(task, event, license_row, verdict, review, score):
                continue
            path = f"{group}/{key}.json"
            if path in files:
                raise ValueError("duplicate approval")
            files[path] = _example(task, event)
            manifest["exported"][group].append({"run_id": key, "path": path})
    return manifest, files


def run(out: Path, include_negatives: bool = False) -> dict:
    report = read(out / "audit_report.json")
    manifest, files = select(load(), report, include_negatives)
    publish(out, manifest, files)
    return manifest
