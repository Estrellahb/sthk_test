"""Support desk: reissue from the current project records."""

import json
from fastapi import HTTPException
from .preview import status
from .release import build_archive
from tools.customer_verify import read


def inspect(db, media):
    record, package = db.execute(
        "SELECT body,zip FROM releases WHERE id='R-17'"
    ).fetchone()
    previous = read(package, strict=False)
    rows, eligible = [], []
    for link in json.loads(record)["mapping"]:
        raw = db.execute(
            "SELECT body FROM tasks WHERE id=? AND batch='SW-08'", (link["task"],)
        ).fetchone()
        t = json.loads(raw[0])
        old, body = previous[link["id"]]
        ready = status(t) == "可交付" and (media / t["media"]).is_file()
        field = "none"
        if not ready:
            field = "review"
        elif (
            old["prompt"] != t["prompt"]
            or old["golden_response"] != t["golden_response"]
        ):
            field = "content"
        elif (media / t["media"]).stat().st_size != len(body):
            field = "media"
        if ready:
            eligible.append(t)
        rows.append(
            dict(
                id=link["id"],
                task=t["id"],
                revision=t["revision"],
                field=field,
                action=(
                    "hold" if not ready else "keep" if field == "none" else "update"
                ),
                evidence=[],
                repair=False,
            )
        )
    return rows, eligible


def reissue(db, media, user):
    rows, tasks = inspect(db, media)
    if not tasks:
        raise HTTPException(409, "无可用记录")
    package, mapping = build_archive(tasks, media)
    read(package, strict=False)
    record = dict(id="R-17", by=user, mapping=mapping)
    db.execute(
        "UPDATE releases SET body=?,zip=? WHERE id='R-17'",
        (json.dumps(record), package),
    )
    return record
