"""Local workbench. The demo gateway supplies the authenticated account in X-User."""

import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from prepare import CASE, restore
from . import incident
from .release import build_archive
from .preview import summarize

ROOT = Path(__file__).resolve().parents[1]
MEDIA = CASE / "media"
DB = os.getenv("A2_DB", "a2.sqlite")
app = FastAPI(title="交付工作台")


@contextmanager
def database():
    restore(DB)
    db = sqlite3.connect(DB, timeout=10)
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            yield db
    finally:
        db.close()


def account(user, role=None):
    batch, _, actual = user.partition(":")
    if batch not in ("SW-08", "CJ-02", "HL-02") or actual not in ("review", "ship"):
        raise HTTPException(403, "账号无效")
    if role and actual != role:
        raise HTTPException(403, "请切换操作角色")
    return batch


def task(db, batch, key):
    row = db.execute(
        "SELECT body FROM tasks WHERE batch=? AND id=?", (batch, key)
    ).fetchone()
    if not row:
        raise HTTPException(404, "题目不存在")
    return json.loads(row[0])


@app.get("/")
def home():
    return FileResponse(ROOT / "app/index.html")


@app.get("/page.js")
def script():
    return FileResponse(ROOT / "app/page.js", media_type="text/javascript")


@app.get("/api/desk")
def desk(x_user: str = Header()):
    batch = account(x_user)
    with database() as db:
        tasks = [
            json.loads(r[0])
            for r in db.execute(
                "SELECT body FROM tasks WHERE batch=? ORDER BY id", (batch,)
            )
        ]
        history = [
            json.loads(r[0])
            for r in db.execute(
                "SELECT body FROM releases WHERE batch=? ORDER BY rowid DESC", (batch,)
            )
        ]
        jobs = (
            json.loads((CASE / "production/jobs.json").read_bytes())
            if batch == "SW-08"
            else []
        )
        return {"batch": batch, "tasks": tasks, "history": history, "jobs": jobs}


@app.get("/api/media/{key}")
def media(key: str, x_user: str = Header()):
    with database() as db:
        return FileResponse(MEDIA / task(db, account(x_user), key)["media"])


class Change(BaseModel):
    revision: int
    prompt: str | None = None
    golden_response: str | None = None
    note: str | None = None
    decision: str | None = None


@app.post("/api/tasks/{key}")
def amend(key: str, change: Change, x_user: str = Header()):
    batch = account(x_user, "review")
    with database() as db:
        item = task(db, batch, key)
        if change.revision != item["revision"]:
            raise HTTPException(409, "资料已更新，请刷新")
        updates = change.model_dump(exclude_none=True, exclude={"revision"})
        if "decision" in updates and updates["decision"] not in (
            "approved",
            "returned",
        ):
            raise HTTPException(422, "无效结论")
        if any(
            not updates[k].strip()
            for k in ("prompt", "golden_response")
            if k in updates
        ):
            raise HTTPException(422, "内容不能为空")
        if updates.get("prompt", item["prompt"]) != item["prompt"]:
            item["edition"] += 1
        if any(
            k in updates and item[k] != updates[k]
            for k in ("prompt", "golden_response")
        ):
            item["revision"] += 1
        item.update(updates)
        db.execute("UPDATE tasks SET body=? WHERE id=?", (json.dumps(item), key))
        return item


class Report(BaseModel):
    revision: int
    edition: int
    cold: list[dict]
    visual: str
    manifest: str
    unique: bool


@app.post("/api/reports/{key}")
def report(key: str, packet: Report, x_user: str = Header()):
    # The local feeder stands in for an authenticated upstream service.
    if x_user != "feed":
        raise HTTPException(403, "仅供上游回传")
    with database() as db:
        row = db.execute("SELECT batch FROM tasks WHERE id=?", (key,)).fetchone()
        if not row:
            raise HTTPException(404, "题目不存在")
        item = task(db, row[0], key)
        if (item["revision"], item["edition"]) != (packet.revision, packet.edition):
            raise HTTPException(409, "回传版本不匹配")
        item.update(packet.model_dump())
        db.execute("UPDATE tasks SET body=? WHERE id=?", (json.dumps(item), key))
        return item


class Selection(BaseModel):
    ids: list[str]


@app.post("/api/preview")
def preview(selection: Selection, x_user: str = Header()):
    batch = account(x_user, "ship")
    if not selection.ids or len(set(selection.ids)) != len(selection.ids):
        raise HTTPException(422, "请选择不重复的题目")
    with database() as db:
        return summarize([task(db, batch, key) for key in selection.ids])


@app.post("/api/releases")
def release(selection: Selection, x_user: str = Header()):
    batch = account(x_user, "ship")
    if not selection.ids or len(set(selection.ids)) != len(selection.ids):
        raise HTTPException(422, "请选择不重复的题目")
    with database() as db:
        items = [task(db, batch, key) for key in selection.ids]
        summary = summarize(items)
        if not summary["ready"]:
            raise HTTPException(409, "有题目未就绪，请先核对清单")
        package, mapping = build_archive(items, MEDIA)
        record = {"id": uuid.uuid4().hex, "mapping": mapping, "by": x_user}
        db.execute(
            "INSERT INTO releases VALUES(?,?,?,?)",
            (record["id"], batch, json.dumps(record), package),
        )
        return record


@app.get("/api/releases/{release_id}")
def download(release_id: str, x_user: str = Header()):
    batch = account(x_user, "ship")
    with database() as db:
        result = db.execute(
            "SELECT zip FROM releases WHERE batch=? AND id=?", (batch, release_id)
        ).fetchone()
        if not result:
            raise HTTPException(404, "无此交付")
        return Response(
            result[0],
            media_type="application/zip",
            headers={"Content-Disposition": "attachment; filename=HSS_Delivery.zip"},
        )


def incident_account(user):
    if account(user, "ship") != "SW-08":
        raise HTTPException(403, "非松湾交付账号")


@app.post("/api/incident/scan")
def inspect_release(x_user: str = Header()):
    incident_account(x_user)
    with database() as db:
        return {"rows": incident.inspect(db, MEDIA)[0]}


@app.post("/api/incident/apply")
def regenerate(x_user: str = Header()):
    incident_account(x_user)
    with database() as db:
        return incident.reissue(db, MEDIA, x_user)
