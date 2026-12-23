"""本地打包，不联网。仅保留本场自愿附上的、已经脱敏的 events.jsonl。"""

import argparse
from datetime import datetime
import os
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
OMIT = {
    ".git",
    ".venv",
    "__pycache__",
    "node_modules",
    ".pytest_cache",
    ".ruff_cache",
    ".DS_Store",
    ".idea",
    ".vscode",
    "dist",
    "case",
    "handoff",
}
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--with-evidence", action="store_true", help="附上已由本人检查脱敏的本场记录"
    )
    args = parser.parse_args()
    out = ROOT.parent / ("A2-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".zip")
    n = size = 0
    with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for base, dirs, files in os.walk(ROOT):
            dirs[:] = [
                d for d in dirs if d not in OMIT and not (Path(base) / d).is_symlink()
            ]
            for name in sorted(files):
                path = Path(base) / name
                key = path.relative_to(ROOT).as_posix()
                if (
                    name in OMIT
                    or path.is_symlink()
                    or name.endswith((".db", ".zip", ".pyc", ".pem", ".key"))
                    or ".sqlite" in name
                    or key == "app/page.js"
                ):
                    continue
                if name.startswith(".env") and name != ".env.example":
                    continue
                if (
                    key.startswith("exam-evidence/")
                    and key != "exam-evidence/.gitignore"
                ):
                    if not args.with_evidence or key != "exam-evidence/events.jsonl":
                        continue
                z.write(path, key)
                n += 1
                size += path.stat().st_size
    print(out, n, "个文件")
    if n > 10000 or size > 250 * 1024**2 or out.stat().st_size > 50 * 1024**2:
        raise SystemExit("超出上限，请先清理再重新打包。")
    print("上传前请打开 ZIP，核对源码、交接说明及脱敏情况。")
