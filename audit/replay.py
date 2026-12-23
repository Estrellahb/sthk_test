"""Bounded interpreter for the archived survey programs. All I/O is virtual."""


def _execute(program: list[str], rows: list) -> tuple[int, dict | None, list[str]]:
    reads = []
    table = []
    selected = None
    for line in program:
        match line.split():
            case ["read", path]:
                reads.append(path)
                if path != "input.csv":
                    return 2, None, reads
                table = list(rows)
            case ["absolute"]:
                table = [(key, abs(value), gain) for key, value, gain in table]
            case ["scale"]:
                table = [(key, value * gain, gain) for key, value, gain in table]
            case ["max" | "min"] if table:
                selected = (max if line == "max" else min)(table, key=lambda row: row[1])
            case ["emit"] if selected:
                return 0, {"channel": selected[0], "value": selected[1]}, reads
            case ["emit", key, value] if value.removeprefix("-").isdecimal():
                return 0, {"channel": key, "value": int(value)}, reads
            case _:
                break
    return 1, None, reads


def replay(task: dict) -> list[dict]:
    """Execute each input independently. The archive's grader never runs the program."""
    traces = []
    for case in ("original", "shift", "flip"):
        rows = task["inputs"][case]
        values = {key: reading * gain for key, reading, gain in rows}
        key = sorted(values, key=values.get, reverse=task["direction"] == "max")[0]
        rc, result, reads = _execute(task["program"], rows)
        traces.append({
            "evidence_id": f"{task['evidence_id']}-{case}",
            "case": case, "exit_code": rc, "reads": reads, "output": result,
            "passed": rc == 0 and result == {"channel": key, "value": values[key]},
        })
    return traces
