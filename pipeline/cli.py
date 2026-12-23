"""从仓库根目录执行；所有运行产物位于 PIPELINE_OUT（默认 runs）。"""
import argparse
import json
import os
from pathlib import Path

from .io import read


def parser():
    root = argparse.ArgumentParser(prog="pipeline", description="园区调度 · 离线评测")
    sub = root.add_subparsers(dest="command", required=True)
    synth = sub.add_parser("synthesize", help="将素材绑定为一批任务")
    synth.add_argument("--seed", type=int, default=42)
    synth.add_argument("--count", type=int, choices=[20], default=20)
    for cmd in ("run", "resume"):
        command = sub.add_parser(cmd)
        command.add_argument("--workers", type=int, choices=range(1, 5), default=1)
    sub.add_parser("audit", help="分列核对历史档案与本地回放")
    sub.add_parser("export", help="按核准清单交付").add_argument(
        "--include-negatives", action="store_true")
    return root


def execute(args, out: Path):
    if args.command == "synthesize":
        from domains import REGISTRY
        from .batch import assemble
        scenario = read(Path(os.environ.get("PIPELINE_SCENARIO", "configs/replay.json")))
        items = REGISTRY["energy_dispatch"].synthesize(args.seed, args.count)
        batch = assemble(out, items, args.seed, scenario)
        return {"batch_id": batch["batch_id"], "count": len(batch["plans"])}
    if args.command in {"run", "resume"}:
        from .scheduler import run
        return run(out, args.workers, resume=args.command == "resume")
    if args.command == "audit":
        import audit
        attempts = out / "attempts.json"
        report = audit.run(read(attempts) if attempts.exists() else [], out)
        return {k: {field: report[k][field] for field in ("raw_attempts", "valid_runs", "pass_runs")}
                for k in ("synthetic_rehearsal", "vendor_delivery")}
    if args.command == "export":
        import export
        manifest = export.run(out, include_negatives=args.include_negatives)
        return {k: len(v) for k, v in manifest["exported"].items()}


def main():
    cli = parser()
    args = cli.parse_args()
    out = Path(os.environ.get("PIPELINE_OUT", "runs"))
    try:
        result = execute(args, out)
    except (OSError, ValueError) as exc:
        cli.exit(1, f"{args.command}: {exc}\n")
    print(json.dumps(result, ensure_ascii=False))
