"""三档提问共用业务规则与答题格式。"""

RULES = """同一个园区在相同条件下比较两套调度策略。每套策略都有东、西两栋楼的分表记录。园区想降低晚高峰用电。这里的园区峰值指 17:00–21:00 四个小时内，园区总表的小时平均净功率最大值。你只需复核已有记录，无需设计调度方案。

- power_curves.png：每个面板标有策略和电表编号。横轴 17:00、18:00、19:00、20:00 分别表示从该时刻开始的一小时；纵轴是整数格数。实心点为实测，空心点或该时刻无点表示缺测，不能补零、插值或沿用前值。
- meters.csv：按 meter_id 关联楼栋 building 和倍率 kw_per_tick（正整数，单位 kW/格），只用 valid=1 的电表，每栋楼各一块有效表。面板顺序和表格行序无关。
- 楼栋净功率 = 图中格数 × 该表倍率。正值为从电网取电，负值为向电网送电，按原符号计算。先加同一小时两栋楼的净功率，再取四小时中的最大值。不得把各楼各自的峰值相加，也不要把累计电量当功率。"""

OUTPUT = """只在 result.json 写一个 JSON 对象，仅含 channel 和 value。查楼栋时 channel 填电表编号，查园区峰值时填指定策略编号，比较策略时填峰值更低的策略编号。value 是以 kW 计的整数，不附单位或解释。"""


def render(difficulty: str, params: dict) -> str:
    if difficulty == "basic":
        hour = params["hour"]
        question = (f"策略 {params['strategy']} 下，{params['building']}在 "
                    f"{hour}:00–{hour + 1}:00 的平均净功率是多少？")
    elif difficulty == "advanced":
        question = f"策略 {params['strategy']} 下，17:00–21:00 园区总表的最高小时平均净功率是多少？"
    elif difficulty == "hard":
        current, proposed = params["strategies"]
        question = (f"运营人员建议用 {proposed} 替换 {current}。只按园区削峰目标，"
                    "哪套策略的园区峰值更低？比另一套低多少 kW？")
    else:
        raise ValueError("未知题型")
    return f"{RULES}\n\n{question}\n\n{OUTPUT}"
