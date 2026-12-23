"""可选的记录练习；不打包、不联网，不决定能否交卷。"""

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("probe", help="检查练习文件").add_argument("code")
    commands.add_parser("record-on", help="授权记录本仓后续专用会话的可见事件")
    commands.add_parser("record-off", help="停止新增记录，保留已有材料")
    args = parser.parse_args()
    if args.action == "probe":
        probe = ROOT / "practice/probe.txt"
        if probe.resolve() != probe or not args.code.strip():
            raise SystemExit("请使用普通练习文件及非空练习码")
        ok = probe.read_text(encoding="utf-8-sig").strip() == args.code
        print("PASS" if ok else "WAIT")
        return 0 if ok else 1
    folder = ROOT / "exam-evidence"
    if folder.resolve() != folder:
        raise SystemExit("记录目录不能是链接")
    folder.mkdir(exist_ok=True)
    marker = folder / ".record-enabled"
    if args.action == "record-on":
        if not marker.exists():
            with marker.open("x", encoding="utf8") as f:
                f.write("A-H3\n")
        print("已授权本项目。新建专用会话；停止记录：python exam.py record-off")
    else:
        marker.unlink(missing_ok=True)
        print("已停录，原有记录保留。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
