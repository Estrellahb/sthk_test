"""构造可离线复跑的单个交卷包，只打包协议中的目录与文件。"""
from datetime import datetime
import json
import os
from pathlib import Path
import stat
import zipfile

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "contracts/starter.json").read_text("utf-8"))
EXCLUDE = {"__pycache__", "venv", "runs", "dist", "build", "node_modules"}
SUFFIXES = {".py", ".sh", ".png", ".md", ".json", ".jsonl", ".csv", ".toml"}


def regular(path: Path):
    mode = path.lstat()
    if path.is_symlink() or (getattr(mode, "st_file_attributes", 0)
                             & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError(f"不接受符号链接或重解析点：{path}")


def inventory() -> dict[str, Path]:
    files = {name: ROOT / name for name in CONFIG["package_files"]}
    output = Path(os.environ.get("PIPELINE_OUT", "runs")).resolve()
    for name in CONFIG["package_directories"]:
        folder = ROOT / name
        regular(folder)
        if output == folder or output.is_relative_to(folder):
            raise ValueError(f"运行目录不能放在待提交的 {name}/ 中")
        for base, dirs, entries in os.walk(folder):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in EXCLUDE]
            for sub in dirs:
                regular(Path(base, sub))
            for filename in entries:
                path = Path(base, filename)
                if filename.startswith(".") or (path.suffix not in SUFFIXES and filename != "Dockerfile"):
                    continue
                files[path.relative_to(ROOT).as_posix()] = path
    required = set(CONFIG["required_files"])
    required.update(k for k in CONFIG["protected_paths"] if not k.endswith("/"))
    missing = sorted(required - files.keys())
    if missing:
        raise ValueError("缺少文件：" + ", ".join(missing))
    for path in files.values():
        regular(path)
        if not path.is_file():
            raise ValueError(f"不是普通文件：{path}")
    return files


def pack() -> Path:
    files = inventory()
    cards = json.loads(files["review/decision_cards.json"].read_text("utf-8"))
    for key in ("data", "recovery"):
        if any(not str(cards.get(key, {}).get(field, "")).strip()
               for field in ("problem", "judgment", "location", "verification", "boundaries")):
            print(f"提醒：{key} 卡尚未填完。")
    target = ROOT / "dist" / datetime.now().strftime("campus-%Y%m%d-%H%M%S-%f.zip")
    target.parent.mkdir(exist_ok=True)
    regular(target.parent)
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as bundle:
        for key, path in sorted(files.items()):
            bundle.write(path, key)
    print(f"{target} · {len(files)} 个文件")
    print("提交前请检查 ZIP 已含你的代码、两条测试和两张卡，且不含密钥或个人资料。")
    return target


if __name__ == "__main__":
    pack()
