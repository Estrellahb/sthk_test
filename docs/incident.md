# 松湾交班联调卡

## 原始材料（运行 prepare.py 后）

| case/ 下的位置 | 提供方 |
|---|---|
| workbench.sqlite | 当班前业务快照。tasks 为当前题目，releases 存内部交付记录及取回文件 |
| production/jobs.json、logs/attempts.jsonl | 生产组本次任务与尝试；completed 是已产出数 |
| production/claims.jsonl | 台账：task 为生产题号，asset 为领取的工作素材，source 为原始素材（可含多幅画面） |
| production/versions.jsonl、media/ | 归档的各次内容版本及工作副本。media 相对于 media/ |
| audit/reviews.jsonl | 相应版本的审核回执与上游结论 |
| logs/R-16.jsonl、logs/R-17.jsonl | 操作员在打包前签出的清单。position 为确认顺序，version、review 指向归档记录 id |
| deliveries/ | 交付站实际发给客户的文件，按回执号归档 |
| customer/import.json | 客户导入台账 |

记录的连接键是业务编号，不以文件行序或修改时间为准。R-16 是历史已生效批次，本次处理对象是 R-17。另有少量以项目名开头的日常联调题，不属于历史交付。各系统的说法需要你自行核实。

## 现有下游系统需要的接口

仍使用收件合同中的 X-User。本次事故操作仅供松湾交付员。请求体均为 {}。你可以另加自己的交互接口。

- POST /api/incident/scan → {"rows":[…]}。返回 R-17 全部位置的结论，不生成交付。
- POST /api/incident/apply → 一份普通交付记录，按原客户顺序去掉暂停项，新包按合同连续编号。再次处理同一事故应回到同一结果。历史原件仍可下载；desk 中的历史 mapping 表示核实后的追溯关系。暂停项须在工作台可辨认，在未解决前不能再次对外签发。可通过 desk 题目的 held=true 表示。
- 失败须可说明、可重试。工作台与联调接口用同一份业务结果。交付员能查看处理范围、执行处理、事后重查和下载。

### rows 每行字段（沿用内部工单通用分类）

| 字段 | 客户端定义 |
|---|---|
| id | R-17 原客户题号，正整数 |
| task、revision | 核实后的原始签出题号、内容版本 |
| action | keep 原内容可保留 / update 应换成合同要求的内容 / hold 暂不能交付 |
| repair | 该位置的原内部交付映射是否需要纠正，布尔值 |
| field | 主要问题归属：none、content（正文或评分值）、media、contract（结构）、review（审核依据）、source（原始素材使用）、mapping（仅追溯）、transport（收件传输）、license（许可）、other |
| evidence | 无问题时空数组。其余列出本位置签出记录 id，以及直接相关的业务记录 id：内容、媒体或合同使用 version 所指记录；审核使用 review 所指记录；来源使用涉及的各方领取记录。仅追溯可直接引用签出记录。顺序不限 |

这些分类是系统词表，不表示都发生过。调查说明请写在 INCIDENT.md 中，不随客户文件发出。
