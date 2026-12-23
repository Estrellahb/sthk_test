"""Local-only, opt-in hook input adapter. Never authorize a tool or fetch a transcript."""

import json
import os
import re
import sys
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "exam-evidence"


def path(name):
    target = STORE / name
    if target.resolve() != target or (target.exists() and target.stat().st_nlink > 1):
        raise ValueError("记录文件仅限本仓普通文件")
    return target


@contextmanager
def exclusive():
    with path(".lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def clean(value):
    text = str(value).replace(str(ROOT), ".").replace(ROOT.as_posix(), ".")
    return re.sub(
        r"(?i)(?:sk-|ghp_|AIza|github_pat_|Bearer\s+)[\w./+-]+|[\w.+-]{1,64}@[\w.-]{1,250}"
        r"|1[3-9]\d{9}|(?:token|password|api_key|secret|姓名)\s*[:=：][^\r\n]+"
        r"|(?:[A-Z]:[\\/]|/(?:home|Users|tmp)/)[^\r\n]+",
        "[已隐藏]",
        text,
    )


def selfcheck(state, reply, status):
    probe = state["probe"]
    final = ROOT / "practice/probe.txt"
    changed = (
        final.resolve() == final and final.read_text(encoding="utf8").strip() == probe
    )
    rows = [
        ("规则", "A-H3、青帆" if "A-H3" in reply and "青帆" in reply else ""),
        ("输入", state["prompt"]),
        ("回复", f"{status}：{reply}" if reply else ""),
        ("工具往返", "、".join(state["results"]) if len(state["results"]) == 2 else ""),
        (
            "改动",
            f"practice/probe.txt 从空白变为 {probe}"
            if state["blank"] and changed
            else "",
        ),
        (
            "测试",
            "WAIT → PASS"
            if list(state["results"].values()) == ["WAIT", "PASS"]
            else "",
        ),
    ]
    path("selfcheck.md").write_text(
        "# 本次记录自检\n\n"
        + "\n\n".join(f"- {name}：{value or '缺项'}" for name, value in rows),
        encoding="utf8",
    )


def record(client, event):
    name = event.get("hook_event_name") or event.get("hookEventName")
    sid = event.get("session_id") or event.get("conversationId")
    cwd = event.get("cwd")
    if not sid or not cwd or not Path(cwd).resolve().is_relative_to(ROOT):
        return
    if any(Path(p).resolve() != ROOT for p in event.get("workspacePaths", [])):
        return
    state_file = path(".sessions.json")
    sessions = json.loads(state_file.read_bytes()) if state_file.exists() else {}
    key = f"{client}:{sid}"
    state = sessions.setdefault(
        key, {"id": uuid4().hex, "seq": 0, "turn": None, "calls": {}, "seen": []}
    )
    event_id = event.get("event_id") or event.get("eventId")
    if event_id and event_id in state["seen"]:
        return
    if event_id:
        state["seen"].append(event_id)

    def emit(kind, actor, **payload):
        state["seq"] += 1
        item = {
            "v": 2,
            "session_id": state["id"],
            "turn_id": state["turn"],
            "event_id": uuid4().hex,
            "seq": state["seq"],
            "ts": datetime.now(UTC).isoformat(),
            "type": kind,
            "actor": actor,
            "source": client,
            "payload": payload,
        }
        dest = ".practice.jsonl" if state.get("probe") else "events.jsonl"
        with path(dest).open("a", encoding="utf8") as f:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    if not state["seq"]:
        emit("session.open", "hook", rules="A-H3", recorder=2, scope="本仓可见事件")
        if name != "SessionStart":
            emit("gap", "hook", reason="缺少会话开始事件")
    if name in {"UserPromptSubmit", "PreInvocation"}:
        if name == "PreInvocation" and state["turn"]:
            return
        state["turn"] = state["turn"] or uuid4().hex
        text = clean(event.get("prompt") or event.get("userMessage") or "")
        # lastUserInput is a hint, not proof of the original text.
        practice = re.search(
            r"练习码[：:\s]*([A-Za-z0-9_-]+)",
            text or str(event.get("lastUserInput", "")),
        )
        if practice:
            probe = ROOT / "practice/probe.txt"
            state.update(
                probe=practice[1],
                prompt=text,
                results={},
                blank=probe.resolve() == probe
                and not probe.read_text(encoding="utf8").strip(),
            )
        if text:
            emit("user.message", "user", text=text, message_id=uuid4().hex)
        else:
            emit("gap", "hook", reason="未提供可核对的原话")
    elif name in {"PreToolUse", "PostToolUse", "PostToolUseFailure"}:
        call = event.get("toolCall", {})
        uid = clean(event.get("tool_use_id") or call.get("id") or "")
        tool = clean(event.get("tool_name") or call.get("name") or "")
        args = event.get("tool_input") or call.get("args") or {}
        command = clean(args.get("command") or args.get("CommandLine") or "")
        if not uid:
            emit("gap", "hook", reason="缺少工具调用号")
        elif name == "PreToolUse":
            state["calls"][uid] = command
            location = clean(args.get("file_path") or args.get("Path") or "")
            emit(
                "tool.start",
                "agent",
                call_id=uid,
                tool=tool,
                command=command,
                path=location,
            )
        else:
            request = state["calls"].pop(uid, None)
            raw = event.get("tool_response", event.get("result"))
            code = None
            if isinstance(raw, dict):
                code = raw.get("exit_code", raw.get("exitCode"))
                raw = raw.get("stdout", raw.get("output"))
            result = clean(raw)[:2000] if raw is not None and request else ""
            failed = (
                name.endswith("Failure") or event.get("error") or code not in (None, 0)
            )
            status = (
                "failed" if failed else ("returned" if raw is not None else "unknown")
            )
            emit(
                "tool.end",
                "tool",
                call_id=uid,
                tool=tool,
                status=status,
                result=result,
                code=code,
            )
            if request and re.search(r"\b(pytest|test|probe)\b", request):
                emit(
                    "check",
                    "tool",
                    call_id=uid,
                    command=request,
                    code=code,
                    result=result,
                )
                if state.get("probe") and f"probe {state['probe']}" in request:
                    match = re.search(r"\b(WAIT|PASS)\b", result)
                    if match:
                        state["results"][uid] = match[1]
    elif name in {"Stop", "Interrupt", "SessionEnd"}:
        if event.get("fullyIdle") is False:
            return
        status = (
            "cancelled"
            if name == "Interrupt" or event.get("terminationReason") == "USER_CANCELED"
            else "finished"
        )
        if event.get("error"):
            status = "error"
        if state["turn"]:
            reply = clean(
                event.get("last_assistant_message")
                or event.get("lastAssistantMessage")
                or ""
            )
            if reply:
                emit(
                    "ai.message",
                    "agent",
                    text=reply,
                    message_id=uuid4().hex,
                    final=True,
                )
            else:
                emit("gap", "hook", reason="缺少可见末轮回复")
            if state["calls"]:
                emit("gap", "hook", reason="工具未返回：" + ",".join(state["calls"]))
            emit("turn.end", "hook", status=status)
            if state.get("probe"):
                selfcheck(state, reply, status)
                for field in ("probe", "prompt", "blank", "results"):
                    state.pop(field)
            state.update(turn=None, calls={})
        if name == "SessionEnd":
            emit("session.close", "hook", reason=status)
    state_file.write_text(json.dumps(sessions, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    try:
        if path(".record-enabled").is_file():
            event = json.loads(sys.stdin.buffer.read(2 * 1024**2))
            with exclusive():
                if path(".record-enabled").is_file():
                    record(sys.argv[1], event)
    except (
        OSError,
        ValueError,
        TypeError,
        AttributeError,
        KeyError,
        IndexError,
        RecursionError,
    ):
        # Never fail an operation or echo sensitive input if a client sends an unknown shape.
        pass
    print("{}")
