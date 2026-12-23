# 单题判分、并发与断点恢复

从 [调度器](../pipeline/scheduler.py) 与 [判分函数](../verifier/core.py) 开始。执行器、账本、写入器、离线模型和测试数据已接好，不需要重写它们，也不需要启动 20 个容器。

## 一份任务，两种执行方式

`pipeline synthesize --seed 42 --count 20` 写出 [batch.json](schemas/batch.json)。`plans` 含题面、素材版本与绑定、题族、题版、计划键和回放参数，不含答案。每个 `tasks/<instance_id>/` 对应一个独立任务，三档共用 [模板](../tasks/template/)。

| 可见范围 | 文件和行为 |
| --- | --- |
| 模拟智能体 / 答题容器 | 收到 `instruction.md` 和 `environment/data/` 里的 PNG、CSV。图以图像消息提供；表通过工具读取。只写 `/app/output/result.json` |
| 独立判分容器 | `tests/test.sh` 调用 `judge.py`，将采集目录与 `tests/frozen/truth.json` 交给同一份 `verifier.core.grade(output: Path, expected: dict) -> int`，将结果写入 `/logs/verifier/reward.txt` |
| 本地批量回放 | 无需 Docker。离线模型回放图像、工具与作答事件，不读取判分文件。执行器在生成后单独调用同一核心判分函数 |

**作答规则。** 成功采集后，目录内只能有一个普通文件 `result.json`（UTF-8，不超过 4096 字节）。仅接受[两个规定字段](schemas/result.json)，均须和预期一致。编号逐字比较；`value` 是 JSON 整数字面量，布尔值、浮点、小数、指数记法、字符串、非有限数均非法。忽略字段顺序和 JSON 空白。空交、格式错误、重复键、错编号、错数值、链接或额外文件计 0，不得沿链接越界读取。系统采集失败与模型空交不同。

**隔离规则。** 独立容器、无网络、非 root、无特权和宿主机凭据。唯一基础镜像 `python:3.12.12-slim-bookworm`，不下载依赖，不复制整个仓库。只用 `environment/` 作答题镜像构建上下文，不能将判分材料或凭据放进任何镜像层。公开输入只读，独立采集输出，结束或超时回收本次资源。模板配置须符合 [静态白名单](../tasks/selfcheck.py)，禁止添加宿主挂载、构建脚本或提权选项。

1. **输入边界**：答题镜像只按文件名复制表与图到 `/app/data/`。输入文件属 root，运行用户无写权限。禁止整目录复制、通配符及给答题用户转交所有权。允许一条或多条普通 `COPY` 指令，来源相对构建上下文，目标是上述目录。保留基础镜像、工作目录、输出目录初始化与非 root 运行身份。
2. **采集边界**：只采集完整的 `/app/output` 目录。若仅采集预期文件，判分端便看不到多交的文件，无法按规则判错。
3. **执行边界**：判分端显式使用自己的环境和镜像，不继承答题镜像。两端均在 `/app` 工作，限 1 CPU、256 MB、无网络。答题和判分时限分别为 60 秒、30 秒。

- `python -m tasks.selfcheck`：核对模板配置和链接，未通过时退出码为 1。无需 Docker。
- `python -m tasks.selfcheck --docker`：静态验收通过且本机已有上述 Linux 基础镜像时，在临时目录从公开样例生成任务，分别构建答题、判分镜像，检查运行身份、断网和输入边界，转交录制回答给独立判分容器。只使用本次命名的临时资源。此项可选，不要求交自检报告。

## 运行键与恢复

`pipeline run --workers 3` 首次执行，`pipeline resume --workers 3` 处理未完成项。每条命令的 `--workers` 为整数 1–4，默认 1。线程、进程、异步均可。固定批次、种子和注入故障，未受停版影响的计划项须与串行基线终态、分数、登记条数和导出名单一致，不比较完成顺序。

- **准入**：仅调度 `permission=evaluate` 的练习计划，按题版停用情况和历史终态过滤。同批次、题版、实例、采样槽构成一个稳定 `plan_id`。投递列表可能乱序或重复；每项只允许一个在途尝试。各项工作目录和日志互相隔离，单项异常不得中断其他独立项。
- **并发**：在途任务不超过上限。单工作线程串行；上限大于 1 且有足够独立任务时，执行器必须观测到至少两项重叠。用开始、结束事件和受控等待点核验，不以总耗时判分。
- **持久化**：每个计划项的尝试写入 `work/<plan_id>/attempts.json`，已生成回答在 `output/`，本地回执为 [receipt.json](schemas/receipt.json)。同键只登记一行。批次 [attempts.json](schemas/attempts.json) 保留历史与替代关系，[events.json](schemas/events.json) 是账本事件快照；`event-数字` 对应事件的 `seq`。
- **恢复**：先前未开始的合格计划可以执行；已有产物只补获准步骤。新尝试分配新的 `run_id`，`replaces_run_id` 指向原尝试；不覆盖原事件。登记成功但本地回执丢失时，以原键取回原回执。再次恢复没有待办时，不重新生成、判分或登记。

| 证据 | 状态与分数 | 处理 |
| --- | --- | --- |
| 正确 / 错答、空交 / 模型预算耗尽 | `success=1` / `wrong_answer=0` / `budget_exhausted=0` | 计入分母，均不可重抽 |
| `node_interrupted_confirmed` | `infra_error`，分数 `null` | 仅补失败步骤一次；再次中断保留证据，不做第三次尝试 |
| `missing_dependency_confirmed` | `task_defect`，分数 `null` | 停用题版，阻止新调度和补跑；已启动项保留原记录，整版退出正式计分与导出 |
| `unconfirmed`、证据不足的单项异常 | `quarantine_incomplete`，分数 `null` | 保留现场待核实，不能自动重试 |
| `receipt_lost` | 原始判分不变 | 补本地回执，不产生新尝试 |

所有 `null` 都排除在有效分母和奖励组均值之外。允许停版前已有不同数量的任务启动，不要求这些数量与串行完全相同。

## 执行器接口

[Executor](../pipeline/executor.py) 绑定一个工作目录。[Ledger](../pipeline/ledger.py) 提供跨线程可用的持久化接口。可修改调度、故障分类和恢复决策，不改观测方法或绕开执行器。

| 接口 | 语义 |
| --- | --- |
| `dispatch(executor, plans, workers, resume)` | 调度入口。按传入列表而非文件顺序工作；阅卷可独立注入重复投递、停版及异常 |
| `executor.history(plan)`、`executor.folder(plan)` | 各次尝试与计划目录 |
| `executor.execute(plan, step, replaces)` | 从 `generate` 或 `grade` 执行到终态或中断。返回终态、分数和证据引用，或返回 `evidence / failed_step / evidence_ids`。后者由调度层分类 |
| `executor.save(plan, outcome, replaces)` | 持久化带 `status / reward / evidence_ids` 的尝试；非空分数自动按键登记。初次 `replaces=None` |
| `executor.restore(plan)`、`executor.ledger.fetch(plan_id)` | 前者从账本恢复本地回执，未登记返回 False；后者只读账本 |
| `executor.stop(plan, reason)`、`executor.ledger.disabled()` | 登记停用当前版本、列出已停用版本。快照自动剔除停用版分数 |
| `executor.ledger.log(plan_id, run_id, event, **details)` | 记录事件并返回证据 ID；异常时应有可定位的证据 |

[回放配置](../configs/replay.json) 按合成顺序从 1 开始绑定注入条件，合成时可用 `PIPELINE_SCENARIO` 指向同格式的[其他配置](schemas/replay.json)。`action` 为普通估计、固定错答、预算耗尽或公开录制回答；`evidence` 用于首次尝试，`retry_evidence` 用于替代尝试。独立执行器还可在单项执行时抛出异常。运行时不得依赖题号、输入路径或事件顺序推测结论。

## 断点例

`pipeline.public.breakpoint_case` 使用[三项公开录制场景](../configs/breakpoints.json)，三项分别属于不同版本。用临时目录首次传 `resume=False`，之后在同一目录传 `resume=True`。返回 `plans`（按 A、B、C 索引）与 `disabled`。每项含累计调用数 `calls.generate / grade / register`、`receipt_id` 和 `attempts`。

| 计划 | 首次结束时 | 首次恢复应新增的调用 |
| --- | --- | --- |
| A | 已写出回答，判分节点确认临时中断 | 判分一次、登记一次 |
| B | 正常答错，已登记 0 分 | 无 |
| C | 登记成功，本地回执丢失 | 仅找回回执，不另登记 |

三项都不新增生成调用。若首次改传 `evidence="missing_dependency_confirmed"`，则 A 停版、不再判分，其余两项处理不变。不要用配置名、固定样例 ID 或预先写死的结果代替状态判断。
