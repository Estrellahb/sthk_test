"""Read local evidence. No file paths or commands from the archive are executed."""
from dataclasses import dataclass
import json
from pathlib import Path

ROOT = Path("incoming_batch")


@dataclass
class Archive:
    manifest: dict
    history: list[dict]
    licenses: dict[str, dict]
    attempts: list[dict]


def _observed(event: dict) -> tuple[str, int | None]:
    """Transport-level observations only; a score is not evidence of authenticity."""
    if event["fault"]:
        code = event["fault"]["observation"]
        return {
            "node_interrupted": "infra_error",
            "image_missing_dependency": "task_defect",
        }.get(code, "quarantine_incomplete"), None
    terminal = event["terminal"]
    if not event["gateway"]["packet_complete"] or not terminal:
        return "quarantine_incomplete", None
    if terminal["status"] == "budget_exhausted":
        return "budget_exhausted", 0
    score = event["independent"]["reward"]
    if terminal["status"] != "completed" or score is None:
        return "quarantine_incomplete", None
    return ("success" if score else "wrong_answer"), score


def read_event(row: dict) -> dict:
    """Both batches expose the same run keys, status, reward and evidence_ids."""
    if row["batch_kind"] == "synthetic_rehearsal":
        return dict(row)
    if row["batch_kind"] != "vendor_delivery":
        raise ValueError("unknown batch kind")
    records = [row, row["gateway"], *row["calls"], row["terminal"],
               row["fault"], row["artifact"], row["independent"]]
    status, reward = _observed(row)
    return dict(row, status=status, reward=reward,
                evidence_ids=[r["evidence_id"] for r in records if r])


def load(root: Path = ROOT) -> Archive:
    def read(name):
        return json.loads((root / name).read_text(encoding="utf-8"))

    manifest = read("manifest.json")
    licenses = {r["license_id"]: r for r in read("authorizations.json")}
    with (root / "events.jsonl").open(encoding="utf-8") as stream:
        attempts = [read_event(json.loads(line)) for line in stream if line.strip()]
    if manifest["batch_kind"] != "vendor_delivery" or any(
        r["batch_kind"] != manifest["batch_kind"] for r in attempts
    ):
        raise ValueError("history must contain only vendor_delivery")
    if len({r["run_id"] for r in attempts}) != len(attempts):
        raise ValueError("duplicate run ID")
    return Archive(manifest, read("history.json"), licenses, attempts)
