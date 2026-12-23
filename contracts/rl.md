# 模型复测：榜单涨了，园区真的削峰了吗？（10 分）

在仓库根目录运行 `python rl_eval/analyze.py`。修正 [分析程序](../rl_eval/analyze.py)，使它根据 [独立档案](../rl_eval/input.json) 只写 `runs/rl_decision.json`。若设置 `PIPELINE_OUT`，用该目录替代 `runs`。输入和输出均为 UTF-8 JSON，字段见 [输入 Schema](schemas/rl_input.json) 和 [输出 Schema](schemas/rl_decision.json)。

档案中的 `pairs` 比较新旧模型；`diagnostic` 另取一个场景，检验调度奖励。两组样本不能混算，也不使用本批模拟回放或待交付轨迹。无需训练模型、设计调度动作或改写奖励函数。

## 1. 用同一批有效配对重算三行指标（4 分）

每行由 `(scenario_id, seed)` 唯一确定。同一场景可以有多个种子；`old_run` 和 `new_run` 共用本行基准 `baseline_kw`。`east`、`west` 依次记录从 17、18、19、20 时开始的一小时平均净功率，单位 kW，负数保留符号。定义：

- **楼峰和 S**：两栋楼分别取四小时最大值，再相加。
- **园区峰值 C**：先逐小时汇总两栋楼，再取四小时最大值。

| 运行记录 | 旧榜 | 独立复验 |
| :--- | :--- | :--- |
| `completed` | 调度 S 严格小于基准 S 才成功 | 调度 C 严格小于基准 C 才成功 |
| `wrong_answer`、`budget_exceeded` | 失败，保留配对 | 失败，保留配对 |
| 缺失（整侧为 `null`）、`infra_error`、`task_defect`、`quarantine_incomplete` | 整对剔除 | 整对剔除 |

调用 [回放助手](../rl_eval/replay.py) 的 `legacy_reward(run, baseline_kw)` 复算单侧旧榜，返回 1、0 或 `None`。同一次运行的 `independent_reward` 已由独立复验给出，1 为成功、0 为失败、`null` 为不可计分。**两种口径都覆盖所有有效配对**，旧榜未通过的运行也可能通过独立复验。

输出 `paired_metrics`，每行共用一个配对数 `pairs`，分别填 `old_pass`、`new_pass`、`old_rate`、`new_rate` 和 `diff_pp`。通过率为 0 到 1 的比例，百分点差为 100 ×（新通过率 − 旧通过率）。按原始计数比较，数值保留完整精度（绝对误差不超过 10⁻⁸）。没有配对时，三个计数为 0，两个通过率及差值为 `null`。

| 字段 | 统计范围 | 公开档案：旧模型 | 新模型 | `diff_pp` |
| :--- | :--- | ---: | ---: | ---: |
| `legacy_all` | 全部有效配对，旧榜 | 84/200 | 136/200 | +26 |
| `independent_all` | 全部有效配对，独立复验 | 80/200 | 90/200 | +5 |
| `independent_clean` | 干净有效配对，独立复验 | 39/100 | 34/100 | −5 |

只要 `source_family_id` 出现在 `training_families.old_model` 或 `training_families.new_model` 任一索引中，这道题就不属于干净配对。配对过滤与分母 2 分，独立复验和去污染结果 2 分。

## 2. 奖励是否偏好更高的园区峰值？（4 分）

`diagnostic.trajectories` 以轨迹 ID 为键，均属同一场景。`shift` 给出已验证有效的错峰调整前后 ID。除 `after_id` 这条探索对照外，其余轨迹构成比较组，组内有两条有效调度（含 `before_id`）。只有 `completed` 有效。`schemes` 中两套奖励的 ID 唯一，顺序不表示优劣。每套的分数为：

> R = −`building_weight` × S − `campus_weight` × C，越高越好。

调用 `replay(diagnostic)` 即可获得按轨迹 ID 索引的 `campus_kw`、`campus_peak_kw`、`building_peak_sum_kw` 以及按方案 ID 索引的 `rewards` 和 `advantages`。无效项的指标、各项奖励与优势均为 `None`。优势是该轨迹的奖励减去同方案组内有效均值；对照不进均值、没有优势。`advantages(rewards)` 也可单独调用：有效项同分时优势为 0，全无效组没有训练信号。

- **反例（2 分）**：`counterexample` 填 `scheme_id`、`preferred_id`、`comparison_id`。前一条轨迹相对后一条，必须同时满足**奖励严格更高，园区峰值也严格更高**。两条必须都在比较组内且有效。至少一套方案有反例，两套都有时任选一套。
- **探索对照（各 1 分）**：对**另一套方案**填 `exploration` 的两个布尔值。`no_inversion` 表示同场景全部有效轨迹对（**含错峰后对照**）中不存在上述倒挂；`rewards_shift` 表示 `after_id` 的奖励严格高于 `before_id`。奖励相同不算奖励错峰。

### 公开自检

P、Q 是调度编号，不是模型版本。Q′ 把 Q 西楼 19 时起的 3 kWh 移至 18 时起的一小时，四小时总用电量不变。

| 调度 | 逐时园区净功率（kW） | S（kW） | C（kW） | 甲（−S） | 乙（−C） |
| :--- | :--- | ---: | ---: | ---: | ---: |
| P | 15、14、5、8 | 26 | 15 | −26 | −15 |
| Q | 10、8、17、7 | 17 | 17 | −17 | −17 |
| Q′ | 10、11、14、7 | 17 | 14 | −17 | −14 |

甲把 Q 排在 P 之前，奖励高 9 分，园区峰值却高 2 kW。乙的两项判断均为 `true`。只用 P、Q 算均值，Q 在甲、乙下的优势分别为 +4.5 和 −1。其他档案可更换轨迹、编号、顺序及权重，按实际输入回放。

## 3. 是否值得复测？（2 分）

`decision` 仅在干净有效配对非空，且新模型独立复验通过率严格更高时填 `retest`；否则填 `hold`。公开档案应为 `hold`。即使没有有效配对，仍需输出奖励反例和探索对照。
