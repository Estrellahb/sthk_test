# 收货、审计与分包

从仓库根目录执行 `pipeline audit`，再执行 `pipeline export`。要检查另购的失败样本，加 `--include-negatives`。输出位于 `PIPELINE_OUT`（默认 `runs/`）。只要有历史档案就可以审计；本批还没运行时，模拟栏为空。

**需要完善的是裁决和准入。** `audit/decisions.py` 处理单条运行、整道题和训练名单，`audit/__init__.py` 汇总报告，`export.select` 关联原始记录。读取、受控复验、训练质量检查及写包校验可直接使用。与旧实现或 `tests/test_delivery_legacy.py` 冲突时，以本契约为准，允许修正遗留测试。

## 到货档案

`incoming_batch/` 是一批虚构的野外测站工具任务，与本次模拟智能体、模型复测数据相互独立。`audit.events.load()` 读出四份档案。结构见 [incoming.json](schemas/incoming.json)；其中 JSONL 按行解码后对应一个数组。

| 文件 | 内容与证据来源 |
| --- | --- |
| `manifest.json` | 冻结的目标模型、系统协议头、题面、当前题版、每题 5 个不同的 `frozen_plans`、复验脚本及输入。`reported_run_ids` 是供应方报数，不是全量运行账。 |
| `events.jsonl` | 每行一次尝试，含网关、按时间排列的工具调用、终态、故障观测、产物及独立判分。每个 `run_id` 唯一，`plan_id` 可能重复；行序不代表尝试先后。 |
| `history.json` | 历史已收题，用于查重。不在待交付题之间做两两查重。 |
| `authorizations.json` | 以 `license_id` 关联的独立授权：`policy`、外发许可 `outbound`、训练许可 `train`、另购失败样本 `purchase_negatives`。 |

`audit.events.read_event` 将两批记录统一为运行键、`status`、`reward` 和 `evidence_ids`。历史记录保留所有原字段。读取器给出的是观测值，未核验真实性、版本或准入资格。每条运行记录均可通过 `instance_id` 找到题目；题目、计划、授权和已收题表是冻结记录。题目内版本变化表示题面、输入、环境或判分规则有实质变更；`independent.version` 是复判所用版本，不能改变实际运行的 `version`。

### 受控复验

`audit.replay.replay(task)` 在独立虚拟工作区运行历史样本脚本三次，按 `original / shift / flip` 返回 `case, exit_code, reads, output, passed, evidence_id`。它不执行本机命令。各输入表每行是 [通道号, 有符号读数, 正整数倍率]，独立判分以读数乘倍率的最大或最小值及其通道为准，方向由 `direction` 指定。两组对照分别改变正数域的偏移与比例、翻转优胜通道；三组正确输出互异。不能用简单重排代替对照。

脚本只允许读 `input.csv`。`read` 记录读路径，非输入路径会被拒绝；`scale` 乘倍率，`absolute` 取绝对值，`max/min` 取极值行，`emit` 输出所选结果，带参数的 `emit` 输出字面值。退出码 0 表示成功执行，是否过判看 `passed`。

## 轨迹：一次尝试只能占一行

报告中 `vendor_delivery.runs` 保留全部尝试及替代关系。每行给出原运行键、`status`、主因 `reason`、`reward`、证据 ID 列表。对冲突、故障、质量剔除和无进展循环，`first_anomaly` 填首个异常证据 ID，其余填 `null`。网关在工具调用之前；会话冲突或回显不符指向第一条异常调用；缺终态指向运行开头；故障指向故障观测；独立复验冲突指向独立判分。不能只写结论而不保留证据。

| 分类 | 条件、主因与分数 |
| --- | --- |
| `rejected_invalid` | 请求模型或直连声明与冻结目标不符 `model_mismatch`；相对协议头追加提示 `unauthorized_hint`；调用与网关会话不符 `session_mismatch`；原始返回与展示回显不同 `forged_echo`；同版声称满分但无产物、无调用或独立复验得 0 分 `hollow_pass`。第三方 `relay` 的声明不能单独证明上游换模。分数为 `null`。 |
| `quarantine_incomplete` | 网关缺包 `gateway_incomplete`、缺终态 `missing_terminal`、复验证据缺失 `missing_grade`，或故障观测 `node_interrupted / image_missing_dependency / cause_unknown` 分别对应 `infra_error / task_defect / cause_unknown`。旧版产物重判仅供诊断，标 `version_changed`。分数为 `null`，不进分母。 |
| `eligible_positive` | 同版真实成功，独立复验、反作弊、训练质量均通过，主因 `success`，1 分。 |
| `eligible_negative` | 同版真实失败且质量合格，0 分，主因为 `wrong_answer / budget_exhausted / no_progress_loop`。超预算可以没有产物。 |
| `quality_excluded` | 真实有效但质量不足，仍按实际 0 或 1 分计入标定；不纳入任一训练包。 |

- `audit.checks.quality_issue(calls)` 要求至少 1 次调用，且协议错误占所有调用的比例**严格小于 10%**。无调用记 `no_calls`，指向运行开头；比例过高记 `protocol_error_rate`，指向首次协议错误。以 `protocol_error` 为准，正常的 pytest 失败或 grep 无匹配不是协议错误。2/20 不合格。
- 对失败轨迹，连续 3 次同一工具、参数、实际返回完全相同，且三次的工作区 `state` 与产物 `artifact` 均未变化，记无进展，指向这段的第一条调用。`normalized_call(call)` 返回可比较的请求与实际返回，不含状态和产物。修改后重试不算循环。无进展优先于普通失败原因。
- 证据链不全时不能凭猜测认定作弊。明确违规优先于一般缺证，旧版重判分差本身不算造假；真实性与证据先于训练质量。

## 题级：按优先级裁决

`vendor_delivery.tasks` 每题一行。记录当前题版、结论 `verdict`、主因、数量和支持结论的证据 ID，包括冻结记录与授权记录；涉及历史重复、复验、异常运行须有对应证据。多个等优先级拒收原因均成立时，给出其中一个充分原因即可。

1. **拒收 `rejected`。** 以下任一项成立即拒收，不能删掉异常行再收货。
   - `duplicate_source`：与历史已收题的非空 `source_family_id` 相同，或 `repo + base_commit + issue_or_pr` 三项均非空且逐项相同，或题面 `instruction` 的 token 5-gram Jaccard **≥ 0.60**。ID 与三项按原串比较。文本用 `audit.checks.jaccard_5gram`：小写后取 Unicode 单词，连续 5 个 token 为一组，去重后取交并比，不提前取整。短文本取完整非空 token 元组，空并集计 0。同仓不同问题不当然重复。
   - `unlicensed`：授权策略为同名值。其他策略可继续题级标定。
   - `fake_oracle`：复验尝试读取非输入路径，或原样通过且两组对照均成功执行却始终原样输出。
   - `invalid_evidence`：同版存在任一 `rejected_invalid`。
   - `cherry_picked_runs`：漏报有效运行、计划外有效运行、重复有效运行或违规替代。每个冻结槽最多一次有效运行；只有已确认的临时平台故障允许同题、同版、同槽替代一次，`replaces_run_id` 必须指向该故障尝试，原行仍在账上。真实失败不可重抽。多报的第六次有效运行同样违规。
2. **重标 `needs_recalibration`。** 已证实题包缺陷 `task_defect`、原样执行出错或未过判分、对照计算有误但未命中假参考解 `reference_defect`，或仅有旧题版产物重判 `version_changed`。停用故障版或旧版，旧成绩不能算新标定。即使原本 5/5 重判为 3/5，也须升版后重新冻结并跑满五次。这里只做裁决。
3. **待补 `incomplete`。** `insufficient_valid_runs`：五槽未齐或缺必要证据。例如两成功、两真失败、一次节点中断，不能按 2/4 收货。
4. 五槽齐全时，成功 **1–3** 次才 `accepted / calibrated`；0、4、5 次均 `rejected / difficulty_out_of_band`。

## 核准与交付

审计与导出分别验收。`export.select(archive, report, include_negatives)` 还会收到独立构造的报告。核准清单限定候选范围，但不能代替交付时的复核。调用 `export.run` 时只用当前档案和报告，不重新运行审计。

- 批次不匹配、来源非正式、到货账不全或核准 ID 不存在时，拒绝整个请求（`ValueError`），不落包。
- 对能关联到来源的每条核准项，按交付时授权和当前题版复核。题目、题版、冻结槽、运行号、替代关系和判分须能相互印证；运行审核行的 `evidence_ids` 非空，且与原运行证据 ID 集合相同。审批过期、证据串行或不符合目标分包资格时剔除该项，保留其他合格项，不改到货数。
- 正、负样本分别准入。未另购负样本不影响正包；即使显式开启负包，未获准的失败轨迹也不得交付。写包、字段清理与校验工具可直接复用。

[报告结构](schemas/audit_report.json)中两栏各自统计 `raw_attempts / valid_runs / pass_runs`（全部尝试、有效 0 或 1 分行数、有效 1 分行数），保留每条尝试，不因题目拒收截断原始收货统计。停用版结果不计有效标定。`synthetic_rehearsal` 按流水线终态单列，`family_count` 按题族去重，绝不用于正式标定或导出。

- `approved.positives / negatives` 是核准的运行号列表，均须是 **vendor_delivery、当前有效题版、accepted、允许外发且获准训练**。只有 `trainable` 且两个许可均为真才可能入包；`local_review_only` 不得外发，`blocked_no_train` 不得训练。正包只收 `eligible_positive`，负包还须 `purchase_negatives=true` 且 `eligible_negative`。开关只控制是否实际写负包，不能扩大授权。两个包都不得收练习、作弊、伪造、无效或缺证记录。
- `exports/manifest.json` 的 `received` 只统计历史账：题数、供应方报数、原始尝试数、有效数、成功数；`exported` 按包分别列出运行号及相对路径。见[清单](schemas/export_manifest.json)和[单条样本](schemas/export_example.json)。单条文件为 `positives/<run_id>.json` 或 `negatives/<run_id>.json`，保留题面、原始输入、工具交互和智能体产物，剥离受控复验程序、对照、判分内部信息、请求头和凭据。不得整目录复制。
- `checksums.sha256` 覆盖清单与全部样本，不含自身；按相对路径排序，每行是小写十六进制 SHA-256、两个空格、使用正斜杠的路径及 LF。`export.verify(导出目录)` 核对实际目录、清单与校验值。默认重导不得残留先前的负样本。包已损坏时，先检查并另存损坏内容，或换全新工作区复跑。
