import io
import json
import zipfile

import pytest
from fastapi.testclient import TestClient

from app import main


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "day.sqlite")
    with TestClient(main.app, headers={"X-User": "SW-08:ship"}) as api:
        yield api


def test_shift(client):
    desk = client.get("/api/desk").json()
    assert desk["batch"] == "SW-08"
    assert desk["tasks"][0]["id"] == "SW-08-31"
    assert [h["id"] for h in desk["history"]] == ["R-17", "R-16"]


def test_review_note(client):
    response = client.post(
        "/api/tasks/SW-08-31",
        headers={"X-User": "SW-08:review"},
        json={"revision": 1, "note": "已复核"},
    )
    assert response.json()["note"] == "已复核"


def test_handover(client):
    shipment = client.post("/api/releases", json={"ids": ["SW-08-31", "SW-08-32"]})
    assert shipment.status_code == 200
    data = client.get("/api/releases/" + shipment.json()["id"])
    with zipfile.ZipFile(io.BytesIO(data.content)) as z:
        records = list(map(json.loads, z.read("data/test.jsonl").splitlines()))
        assert [r["id"] for r in records] == [1, 2]
        assert all(z.read(r["media"]) for r in records)


def test_preview(client):
    data = client.post("/api/preview", json={"ids": ["SW-08-31", "SW-08-32"]}).json()
    assert data["ready"]
    assert (data["images"], data["videos"]) == (1, 1)
    assert len(client.get("/api/desk").json()["history"]) == 2


def test_waiting(client):
    result = client.post("/api/releases", json={"ids": ["SW-08-33"]})
    assert 400 <= result.status_code < 500


def test_report(client):
    rows = client.post("/api/incident/scan", json={}).json()["rows"]
    assert [r["id"] for r in rows] == list(range(1, 501))
    assert all(r["action"] in ("update", "keep", "hold") for r in rows)


def test_reissue(client):
    rec = client.post("/api/incident/apply", json={}).json()
    data = client.get("/api/releases/" + rec["id"])
    with zipfile.ZipFile(io.BytesIO(data.content)) as z:
        assert len(z.read("data/test.jsonl").splitlines()) == len(rec["mapping"]) > 0
