"""可注入故障的单步执行器。调度策略在 scheduler.py 中。"""
from collections import Counter
from pathlib import Path
from time import sleep

from verifier.core import grade
from . import agent
from .io import read, write
from .ledger import Ledger


class Executor:
    def __init__(self, out: Path):
        self.out = out
        self.batch = read(out / "batch.json")
        self.ledger = Ledger(out)

    def folder(self, plan: dict) -> Path:
        return self.out / "work" / plan["plan_id"]

    def history(self, plan: dict) -> list[dict]:
        path = self.folder(plan) / "attempts.json"
        return read(path) if path.is_file() else []

    def restore(self, plan: dict) -> bool:
        receipt = self.ledger.fetch(plan["plan_id"])
        if receipt is None:
            return False
        write(self.folder(plan) / "receipt.json", receipt)
        return True

    def stop(self, plan: dict, reason: str) -> None:
        self.ledger.disable(plan["version"], reason)

    def execute(self, plan: dict, step: str, replaces: str | None = None) -> dict:
        """一次尝试。从 generate 或 grade 起步；暂不解释故障证据。"""
        previous = self.history(plan)
        key = plan["plan_id"]
        run = f"{key}.{len(previous)+1}"
        folder = self.folder(plan)
        case = self.out / "tasks" / plan["instance_id"]
        sim = plan["simulation"]
        evidence = sim.get("retry_evidence" if previous else "evidence")
        ids = []

        def emit(name, **details):
            ids.append(self.ledger.log(key, run, name, **details))

        emit("start", step=step)
        try:
            sleep(self.batch["delay_ms"] / 1000)
            output = folder / "output"
            if step == "generate":
                emit("generate")
                data = case / "environment/data"
                prediction = agent.replay(
                    {"prompt": plan["prompt"], "params": plan["params"]},
                    data / "power_curves.png", data / "meters.csv",
                    sim.get("action", "estimate"), emit)
                if prediction is not None:
                    write(output / "result.json", prediction)
                    emit("write_result", name_in_output="result.json")
            elif step != "grade":
                raise ValueError("不支持的起始步骤")
            if sim.get("action") == "budget":
                return {"status": "budget_exhausted", "reward": 0, "evidence_ids": ids}
            emit("grade")
            if evidence and evidence != "receipt_lost":
                emit("interrupted", reason=evidence)
                return {"evidence": evidence, "failed_step": "grade", "evidence_ids": ids}
            score = grade(output, read(case / "tests/frozen/truth.json"))
            emit("verdict", reward=score)
            return {"status": "success" if score else "wrong_answer",
                    "reward": score, "evidence_ids": ids}
        finally:
            emit("end")

    def save(self, plan: dict, outcome: dict, replaces: str | None = None) -> dict:
        attempts = self.history(plan)
        key = plan["plan_id"]
        run = f"{key}.{len(attempts)+1}"
        record = {name: plan[name] for name in (
            "plan_id", "version", "source_family_id", "instance_id", "batch_kind")}
        record.update(outcome, run_id=run, replaces_run_id=replaces)
        folder = self.folder(plan)
        write(folder / "attempts.json", attempts + [record])
        if record["reward"] is not None:
            receipt = self.ledger.commit(record)
            self.ledger.log(key, run, "register", receipt_id=receipt["receipt_id"])
            if not attempts and plan["simulation"].get("evidence") == "receipt_lost":
                self.ledger.log(key, run, "receipt_lost")
            else:
                write(folder / "receipt.json", receipt)
        return record

    def snapshot(self) -> list[dict]:
        """完整尝试日志保留原记录，停版后只改变正式计分视图。"""
        stopped = self.ledger.disabled()
        records = []
        for plan in self.batch["plans"]:
            for row in self.history(plan):
                if row["version"] in stopped:
                    row.update(status="task_defect", reward=None, disabled=True)
                records.append(row)
        write(self.out / "attempts.json", records)
        write(self.out / "events.json", self.ledger.events())
        return records

    def summary(self) -> dict:
        records = self.snapshot()
        return {"attempts": len(records), "statuses": dict(Counter(r["status"] for r in records)),
                "disabled": sorted(self.ledger.disabled())}
