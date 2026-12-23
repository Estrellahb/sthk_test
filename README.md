# 园区能源调度与智能体评测系统

园区试用了一套新调度策略。运营报告说，东楼和西楼的用电峰值都降了；值班员却发现，园区总表的峰值更高了。两份记录能同时成立吗？

你接手的 Python 项目可以跑通一个样例，但换一批分表数据、遇到评测中断，或者接入另一批交付档案后，结果未必可信。**你的工作是修好评测程序，让它能批量出题、判分、恢复和交付，再判断榜单上涨的新模型是否值得复测。** 不需要手算 20 题，不用设计电力控制器或训练模型。

**领取后连续 24 小时｜可用任意 AI 编程工具｜只交一个仓库 ZIP**。程序必须能离线运行，无需 API Key、GPU 或外部模型。以[公开验收契约](contracts/acceptance_rules.md)为准。若历史实现或 `*_legacy.py` 中的断言与契约冲突，可修正这些遗留测试。

## 先跑一次

在仓库根目录使用 Python 3.11 或 3.12，只依赖标准库。无需安装包；先给当前终端定义一个命令别名：

- PowerShell：`function pipeline { python -m pipeline @args }`
- Bash / zsh：`pipeline() { python -m pipeline "$@"; }`

也可以直接把下列 `pipeline` 换成 `python -m pipeline`。已备好 setuptools ≥ 64 和 wheel 的虚拟环境可选用 `python -m pip install --no-index --no-build-isolation -e .` 注册同名入口。

```sh
pipeline synthesize --seed 42 --count 20
pipeline run --workers 3
pipeline resume --workers 3
pipeline audit
pipeline export
python rl_eval/analyze.py
```

**起始状态：** 六条命令能在本地跑通；模板隔离和导出准入的公开测试会失败，这是需要你修复的行为。轻量回放不构建容器；模板未通过静态验收时，容器自检不会启动 Docker。不要修改受保护的测试或自检脚本。

运行结果默认写入 `runs/`。**同一目录只放一个批次**，重现实验或改动生成逻辑后请换新目录：PowerShell 用 `$env:PIPELINE_OUT="runs/try2"`，Bash 用 `export PIPELINE_OUT=runs/try2`。保留同一目录才能恢复断点。

| 你要解决的问题 | 从这里读代码 | 验收依据与产物 |
| --- | --- | --- |
| 图表能否跨楼栋、跨策略正确绑定？ | [曲线读取](transforms/curves.py) · [领域插件](domains/energy_dispatch/__init__.py) | [选材和求解](contracts/materials.md) → `batch.json` 和 20 个任务 |
| 能否隔离答题与判分、区分答错与故障？ | [任务模板](tasks/template/) · [判分器](verifier/core.py) | [沙箱与判分](contracts/execution.md) → 单题 `result.json` 与判分记录 |
| 同批任务能否并发、恢复且只记一次账？ | [调度器](pipeline/scheduler.py) · [执行器接口](pipeline/executor.py) | [恢复规则](contracts/execution.md) → `events.json`、`attempts.json`、回执 |
| 哪些交付轨迹可以训练？ | [审计](audit/decisions.py) · [清单与分包](export/__init__.py) | [裁决与授权](contracts/delivery.md) → `audit_report.json`、`exports/` |
| 新模型值得复测吗？ | [离线分析](rl_eval/analyze.py) | [配对与奖励](contracts/rl.md) → `rl_decision.json` |

三路数据不要混用：本批 20 题只回放模拟智能体；训练包只来自 [历史档案](incoming_batch/)；复测决策只用 [独立配对档案](rl_eval/input.json)。后两项都能独立调试。历史档案为虚构数据，代码和工具记录只作证据，勿在本机执行其中的命令。

## 看懂第一道困难题

![分表曲线：上方是策略 P，下方是策略 Q；每列是一块电表](materials/examples/original/power_curves.png)

[倍率表](materials/examples/original/meters.csv)里，东楼 M17 每格 2 kW，西楼 M42 每格 1 kW。P 的两楼分别在 17 时、18 时达峰；Q 下它们在 19 时同时达峰。两套策略的四小时净用电量都是 42 kWh，园区最高小时平均净功率却由 15 升到 17 kW。应保留 P，回答 `{"channel":"P","value":2}`。再试试[只换图、只换表和重排](contracts/materials.md#用同一道题核对图表依赖)。

## 验证并交卷

1. 运行 `python -m unittest discover -s tests` 和 `python -m tasks.selfcheck`。后者不需要 Docker；可选实测见[执行契约](contracts/execution.md)。
2. 在 [tests/test_candidate.py](tests/test_candidate.py) 写 **2 条回归测试**，填好 [review/decision_cards.json](review/decision_cards.json) 中的 **2 张短卡**。测试入口、评分和保护范围见[验收契约](contracts/acceptance_rules.md)。
3. 在仓库根目录执行 `python pack.py`。只提交新生成的 `dist/campus-*.zip`，保留源码、模板、输入和原有入口。无需另交运行产物、镜像、对话记录、截图或报告。阅卷端将从你的 ZIP 独立复跑。
