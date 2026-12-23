"""Offline customer structural acceptance. No production access."""

import io
import json
import sys
from zipfile import ZipFile
from pathlib import Path, PurePosixPath

FIELDS = "id media prompt category question_type golden_response evidence_region_or_window rubric_criteria".split()


def check(ok, why):
    if not ok:
        raise ValueError(why)


def read(data, strict=True):
    result = {}
    with ZipFile(io.BytesIO(data)) as z:
        names = ["data/test.jsonl"]
        check(
            sum(i.file_size for i in z.infolist()) <= 150 * 1024 * 1024, "超出收件限制"
        )
        for n, line in enumerate(z.read(names[0]).decode("utf8").splitlines(), 1):
            r = json.loads(line)
            check(type(r.get("id")) is int and r["id"] == n, f"第 {n} 行编号错误")
            if strict:
                check(set(r) == set(FIELDS), f"{n} 字段错误")
                check(
                    all(isinstance(r[k], str) and r[k].strip() for k in FIELDS[1:-1]),
                    f"{n} 文本错误",
                )
                rules = r["rubric_criteria"]
                check(
                    isinstance(rules, list)
                    and rules
                    and all(
                        set(s) == {"criterion", "points"}
                        and type(s["points"]) is int
                        and isinstance(s["criterion"], str)
                        for s in rules
                    ),
                    f"{n} 评分项格式错误",
                )
            path = r["media"]
            ext = PurePosixPath(path).suffix
            check(
                ext in (".png", ".jpg", ".jpeg", ".webp", ".mp4"), f"{n} 无法识别类型"
            )
            folder = "videos" if ext == ".mp4" else "images"
            check(path == f"media/{folder}/{n}_1{ext}", f"{n} 路径不符")
            names.append(path)
            body = z.read(path)
            check(body, f"{n} 媒体为空")
            result[n] = (r, body)
        check(result and sorted(names) == sorted(z.namelist()), "清单与文件不符")
    return result


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("python tools/customer_verify.py HSS_Delivery.zip")
    try:
        rows = read(Path(sys.argv[1]).read_bytes())
    except Exception as exc:
        sys.exit(f"拒收：{exc}")
    v = sum(r["media"].endswith(".mp4") for r, b in rows.values())
    print(
        f"结构验收通过：{len(rows)} 题，图片 {len(rows) - v}，视频 {v}。未核对上游内容。"
    )
