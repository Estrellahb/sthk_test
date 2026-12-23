# 园区削峰题：输入绑定与公开对照

两栋楼错开用电高峰时，各自的峰值之和可能远大于园区总表峰值。请修复 [读数封装](../transforms/curves.py) 和 [园区插件](../domains/energy_dispatch/__init__.py)，使一次 `pipeline synthesize --seed 42 --count 20` 生成 20 个可独立判分的实例。命令须从仓库根目录运行。公开冒烟测试仅检查原样示例和批次接线，不能替代下列验收。

## 一题的两份输入

打开[原样分表图](../materials/examples/original/power_curves.png)和[电表清单](../materials/examples/original/meters.csv)。标题左侧是策略，右侧是电表。横轴 17:00、18:00、19:00、20:00 各代表从该时刻开始的一小时，纵轴是整数格数。纵轴底部可以不是 0。实心点是实测，空心点或该时刻无点都是缺测，禁止按空心点的位置读数、补零、插值或沿用前值。

CSV 编码为 UTF-8，列为 `meter_id,building,kw_per_tick,valid`。按电表编号关联图和表，面板顺序、颜色和表格行序都不参与关联。有效电表的格数乘以该表倍率（kW/格）得到楼栋小时平均净功率。负值表示向电网送电，保留符号。**园区峰值是同一小时两栋楼净功率之和在四小时内的最大值**，单位 kW。即使四个小时合计值全为负也按此定义取最大值。

### 单题入口

`domains.energy_dispatch.solve(image: Path, table: Path, difficulty: str, params: dict) -> dict` 每次以传入的图表为准。参数由清单绑定，题型及参数形状见 [候选池 Schema](schemas/candidates.json)。返回值仅含字符串 `channel` 和整数 `value`，不可解抛出 `ValueError`。做题端将同结构的对象写入 `result.json`。

| 题型与数量 | 参数示例 | 需要哪些实测点 | channel / value |
|---|---|---|---|
| 基础 basic × 8 | `{"strategy":"P","building":"东楼","hour":17}` | 指定策略、楼栋和时刻的一点 | 该楼有效表号 / 该小时楼栋净功率 |
| 进阶 advanced × 8 | `{"strategy":"Q"}` | 指定策略下两楼四小时 | 指定策略 / 园区峰值 |
| 困难 hard × 4 | `{"strategies":["P","Q"]}` | 两套策略、两楼四小时 | 园区峰值较低的策略 / 两个峰值的正差 |

策略编号为单个大写英文字母，电表编号为 M 加两位数字，小时为整数 17–20。困难题的数组依次表示现行方案和拟采用方案。三档均用 [render(difficulty, params)](../domains/energy_dispatch/prompts.py) 生成完整题面，不改提问参数。

### 哪些候选不能用

- **整份素材无效：** 图不可读、表缺必填字段、电表编号重复（含无效表）、有效表倍率不是正整数，或东楼、西楼任一栋的有效表数量不为一。每套策略下每块有效表必须恰有一个面板，否则即使只问另一栋楼也不能用。标记 `valid` 为 `1` 或 `0`；`0` 不参与计算，无须有面板，画出也应忽略。有效倍率为十进制整数字符串。
- **仅该提问不可解：** 所需读数有缺测，或困难题两策略的园区峰值相同。不得为迁就缺测缩短统计窗口。题目不需要的时刻或策略缺测不影响可解性。一个策略有多个小时同为最高也不影响取峰值。

## 批量入口与验收

`domains.energy_dispatch.synthesize(seed: int, count: int) -> list[dict]` 接入 `domains.REGISTRY["energy_dispatch"]`；本批 `count=20`。接口示例见 [domains/example](../domains/example/__init__.py)。实例字段：

| 字段 | 约定 |
|---|---|
| `instance_id` | 批内唯一、可复现、可作任务目录名；沿用 `energy-{seed}-{两位序号}` |
| `material_id`、`source_family_id`、`material_version` | 沿用随仓清单的素材、题族和版本，不为每题另建题族 |
| `difficulty`、`params`、`prompt` | 候选绑定的题型、参数和完整题面 |
| `image`、`table` | 相对仓库根目录的 POSIX 路径：`materials/pool/<material_id>/power_curves.png` 和同目录的 `meters.csv` |
| `answer` | 单题入口的返回对象，仅交给任务写入器保存为判分真值，不进入做题端或模拟回放输入 |

固定素材版本和种子，重复生成的实例 ID、提问、绑定、顺序与真值必须一致。本批 20 题只算一个练习题族，批次类型 `synthetic_rehearsal`，不计入正式标定和训练包。

- **有序选材。** 使用 `transforms.sampler.stream(seed, difficulty)` 逐档读取[预绑定候选流](../materials/candidates.json)。遇到不可用、重复或超出非机制名额的候选，跳过并从同档继续补足。无需重新搜索参数。不同的合法过滤顺序不要求命中同一候选下标。
- **机制配额。** 进阶至少 4 题的指定策略满足“各楼峰值之和 ≠ 园区峰值”。困难至少 2 题中，以各楼峰值之和较低者为优时，优胜者与按园区峰值较低者为优时严格相反；打平不算反转。非机制题上限分别为 4 和 2。
- **语义去重。** 对齐两套策略的有效分表后，使用 `transforms.normalize.canonical_key(difficulty, params, curves, meters)`。题型、参数及规范化输入均相同算重复；改文件名、重排面板或表格都不会产生新题。缺测的两种画法等价。每个输出的答案都应与输入逐项吻合。

### 随仓工具

| 接口 | 数据含义 |
|---|---|
| [read_panels(image)](../transforms/primitives.py) | 从 PNG 像素直接读取面板列表。`Panel` 有 `strategy`、`meter_id`、底部格数 `origin`、每格像素数 `px_per_tick` 和 `points`。`Point` 有起始小时 `hour`、相对底刻度向上的像素偏移 `offset_px`、样式 `solid` 或 `hollow`；无点的时刻没有记录 |
| [read_meters(table)](../transforms/meters.py) | 原序的字符串字典列表；列缺失、文件不可读等读入错误抛 `ValueError` |
| [canonical_key(...)](../transforms/normalize.py) | `curves[(策略, 表号)][小时]` 是整数格数，缺测为 `None` 或无该小时键；`meters[有效表号]` 为 `(楼栋, 整数倍率)`。只接收解析后的数据，不读取文件 |

## 用同一道题核对图表依赖

原样：P 在 17:00 的东楼 M17 为 7 格，倍率 2，西楼 M42 为 1 格，倍率 1，合计 15 kW。P 各楼峰值为 14、12 kW，分别出现在 17:00 和 18:00。Q 各楼峰值降到 10、7 kW，却都在 19:00 达峰。两套策略四小时净用电量同为 42 kWh，园区峰值反而从 15 升到 17 kW。按上表参数，原样基础题应答 `{"channel":"M17","value":14}`，进阶应答 `{"channel":"Q","value":17}`。

下表每行都从原样独立出发，困难题使用相同题面、实例 ID、文件名与参数。各组目录下都有两份同名输入；可以在同一工作路径替换内容后再次调用单题入口。

| 目录（位于 [materials/examples](../materials/examples)） | 相对原样的变化 | P / Q 峰值（kW） | 困难题结果 |
|---|---|---:|---|
| `original` | 无 | 15 / 17 | `{"channel":"P","value":2}` |
| `image_only` | 仅将 Q 的 M42 在 18:00、19:00 的点对调 | 15 / 14 | `{"channel":"Q","value":1}` |
| `table_only` | 仅将 M42 的倍率改为 2 | 26 / 24 | `{"channel":"Q","value":2}` |
| `reordered` | 只改面板和表格行顺序 | 15 / 17 | `{"channel":"P","value":2}` |
