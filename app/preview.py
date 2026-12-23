"""Delivery eligibility used by both the preview and the release route."""


def status(task):
    if task["decision"] != "approved":
        return "待审核"
    if task["visual"] != "pass" or task["manifest"] != "ready":
        return "待预审"
    answers = task["cold"]
    if len(answers) < 4:
        return "待冷测"
    correct = sum(a["result"] == "correct" for a in answers)
    if correct == 4:
        return "需返修"
    if not correct and not task["unique"]:
        return "待复核"
    return "可交付"


def summarize(items):
    rows = [
        {
            "id": t["id"],
            "prompt": t["prompt"],
            "revision": t["revision"],
            "status": status(t),
        }
        for t in items
    ]
    videos = sum(t["media"].endswith(".mp4") for t in items)
    return {
        "rows": rows,
        "images": len(rows) - videos,
        "videos": videos,
        "ready": bool(rows) and all(r["status"] == "可交付" for r in rows),
    }
