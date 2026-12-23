"""Unpack the supplied incident scene once. Never overwrite a working database."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from shutil import copyfile

ROOT = Path(__file__).resolve().parent
CASE = ROOT / "case"


def restore(db):
    if not CASE.exists():
        with TemporaryDirectory(dir=ROOT) as stage:
            with ZipFile(ROOT / "data/scene.zip") as archive:
                archive.extractall(stage)
            Path(stage).rename(CASE)
    db = Path(db)
    if not db.exists():
        copyfile(CASE / "workbench.sqlite", db)


if __name__ == "__main__":
    db = os.getenv("A2_DB", "a2.sqlite")
    restore(db)
    print(f"原始材料：{CASE}  业务库：{db}")
