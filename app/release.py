"""Assemble the client archive and the operator's local crosswalk."""

import io
import json
import zipfile
from pathlib import Path

PUBLIC = (
    "prompt",
    "golden_response",
    "evidence_region_or_window",
    "category",
    "question_type",
    "rubric_criteria",
)


def build_archive(items, media):
    rows, mapping = [], []
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as out:
        for number, t in enumerate(items, start=1):
            extension = Path(t["media"]).suffix
            group = "videos" if extension == ".mp4" else "images"
            name = f"media/{group}/{number}_1{extension}"
            out.writestr(name, (media / t["media"]).read_bytes())
            rows.append({"id": number, "media": name, **{k: t[k] for k in PUBLIC}})
            mapping.append({"id": number, "task": t["id"], "revision": t["revision"]})
        lines = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        out.writestr("data/test.jsonl", lines.encode())
    return data.getvalue(), mapping
