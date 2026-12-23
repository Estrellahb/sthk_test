"""Warehouse demo. X-User stands for an already authenticated warehouse account."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[1]
DB = os.getenv("RETURNS_DB", "returns.sqlite")
app = FastAPI()


def now():
    return os.getenv("RETURNS_NOW") or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def db(write=False):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
    finally:
        conn.close()


with db(True) as conn:
    if not conn.execute("SELECT 1 FROM sqlite_schema WHERE name='orders'").fetchone():
        scripts = [ROOT / "fixtures" / name for name in ("warehouse.sql", "business.sql")]
        seed = "\n".join(p.read_text(encoding="utf-8") for p in scripts if p.exists())
        conn.executescript("BEGIN IMMEDIATE;\n" + seed + "\nCOMMIT;")


def warehouse(c, user, role=None):
    person = c.execute("SELECT * FROM users WHERE name=?", (user,)).fetchone()
    if not person or (role and person["role"] != role):
        raise HTTPException(403, "无操作权限")
    return person["warehouse"]


@app.get("/")
def page():
    return FileResponse(ROOT / "app/index.html")


@app.get("/page.js")
def js():
    return FileResponse(ROOT / "app/page.js", media_type="application/javascript")


@app.get("/health")
def health():
    return {"status": "ok"}


def rows(c, sql, params):
    return [dict(row) for row in c.execute(sql, params)]


@app.get("/api/forecasts")
def forecasts(x_user: str = Header()):
    with db() as c:
        return rows(c, "SELECT * FROM forecasts WHERE warehouse=? ORDER BY package,sku", (warehouse(c, x_user),))


@app.get("/api/stock")
def stock(x_user: str = Header()):
    with db() as c:
        return rows(c, "SELECT * FROM stock WHERE warehouse=? ORDER BY sku", (warehouse(c, x_user),))


@app.get("/api/orders/{order_id}")
def order(order_id: str, x_user: str = Header()):
    with db() as c:
        key = warehouse(c, x_user), order_id
        row = c.execute("SELECT * FROM orders WHERE warehouse=? AND order_id=?", key).fetchone()
        if not row:
            raise HTTPException(404, "本仓无此单")
        lines = rows(c, "SELECT * FROM lines WHERE warehouse=? AND order_id=? ORDER BY sku", key)
        changes = rows(c, "SELECT * FROM ledger WHERE warehouse=? AND order_id=? ORDER BY at DESC,id DESC LIMIT 20", key)
        return dict(row) | {"lines": lines, "ledger": changes}


class WholeLine(BaseModel):
    order_id: str
    sku: str


@app.post("/api/receive-line")
def receive(body: WholeLine, x_user: str = Header()):
    with db(True) as c:
        location = warehouse(c, x_user, "receiver")
        key = location, body.order_id, body.sku
        row = c.execute("SELECT * FROM lines WHERE warehouse=? AND order_id=? AND sku=?", key).fetchone()
        if not row or row["received"]:
            raise HTTPException(409, "未授权或已收货")
        c.execute("UPDATE lines SET received=authorized WHERE warehouse=? AND order_id=? AND sku=?", key)
        c.execute("UPDATE stock SET available=available+? WHERE warehouse=? AND sku=?", (row["authorized"], location, body.sku))
        c.execute("INSERT INTO ledger(warehouse,order_id,sku,at,actor,kind,delta) VALUES(?,?,?,?,?,'line',?)",
                  (*key,now(),x_user,row["authorized"]))
        c.execute("""UPDATE orders SET status='closed' WHERE warehouse=? AND order_id=?
                     AND NOT EXISTS(SELECT 1 FROM lines WHERE warehouse=? AND order_id=? AND received<authorized)""",
                  key[:2]*2)
        return {"received": row["authorized"]}


class Arrival(BaseModel):
    package: str


@app.post("/api/arrivals")
def arrived(body: Arrival, x_user: str = Header()):
    """登记预报到仓，不代表实收或可售。"""
    with db(True) as c:
        site = warehouse(c, x_user, "receiver")
        result = c.execute("UPDATE forecasts SET arrived=1 WHERE warehouse=? AND package=?",
                           (site, body.package))
        if not result.rowcount:
            raise HTTPException(404, "本仓无此预报")
        return {"package": body.package, "arrived": 1}


extension = (ROOT / "app/change.py").is_file()


@app.get("/api/modules")
def modules():
    return {"changes": extension}


if extension:
    from .change import register

    register(app, db, warehouse, rows, now)
