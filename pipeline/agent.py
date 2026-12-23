"""受控回放：只给模型一条消息和两份输入，不查参考解或判分结果。"""
from pathlib import Path
from transforms.meters import read_meters
from transforms.primitives import read_panels


def replay(message: dict, image: Path, table: Path, action: str, emit) -> dict | None:
    emit("image", media="image/png", size=image.stat().st_size,
         instruction=message["prompt"])
    if action == "budget":
        emit("budget_exhausted")
        return None
    panels = read_panels(image)
    meters = read_meters(table)
    emit("read_table", columns=list(meters[0]), rows=len(meters))

    # 回放中的旧模型只尝试读取单楼；复杂问题沿用首面板估计。
    args = message["params"]
    meter = next((row for row in meters if row["building"] == args.get("building")
                  and row["valid"] == "1"), meters[0])
    panel = next((p for p in panels if p.strategy == args.get("strategy")
                  and p.meter_id == meter["meter_id"]), panels[0])
    point = next((pt for pt in panel.points if pt.hour == args.get("hour")), None)
    estimate = point.offset_px // panel.px_per_tick if point else 0
    emit("calculate", reading=estimate, source=panel.meter_id)
    if action == "sample":
        return {"channel": "P", "value": 2}  # 公开断点演示中的录制回答
    if action == "wrong":
        return {"channel": "UNKNOWN", "value": -99999}
    return {"channel": panel.meter_id, "value": estimate}
