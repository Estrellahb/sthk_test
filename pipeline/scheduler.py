"""现有单机调度器：保留已上线的串行路径与补偿逻辑。"""
from pathlib import Path

from .executor import Executor


def classify(evidence: str) -> str:
    if evidence == "missing_dependency_confirmed":
        return "task_defect"
    return "infra_error"


def process(executor: Executor, plan: dict, resume: bool) -> None:
    if plan["version"] in executor.ledger.disabled():
        return
    history = executor.history(plan)
    last = history[-1] if history else None
    if resume:
        if not last:
            return
        if last["reward"] == 1:
            if not (executor.folder(plan) / "receipt.json").exists():
                executor.restore(plan)
            return
    elif last:
        return

    replaces = last["run_id"] if last else None
    result = executor.execute(plan, "generate", replaces)
    if "evidence" in result:
        status = classify(result["evidence"])
        result.update(status=status, reward=None)
        if status == "task_defect":
            executor.stop(plan, result["evidence"])
    executor.save(plan, result, replaces)


def dispatch(executor: Executor, plans: list[dict], workers: int, resume: bool) -> None:
    for plan in plans:
        process(executor, plan, resume)


def run(out: Path, workers: int = 1, *, resume: bool = False) -> dict:
    if not 1 <= workers <= 4:
        raise ValueError("workers 必须为 1–4")
    executor = Executor(out)
    dispatch(executor, executor.batch["plans"], workers, resume)
    return executor.summary()
