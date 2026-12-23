# 客户收件合同 · 试题版 1

客户只接收中性文件名 **HSS_Delivery.zip**。不同批次交给客户的文件名相同，内部用交付号区分。ZIP 根目录结构如下（示例为一图一视频，实际按选中数量和顺序）：

    data/test.jsonl
    media/images/1_1.png
    media/videos/2_1.mp4

data/test.jsonl 为 UTF-8，每行一个对象，无空行。每包从 1 连续编号；第一个数字是题号，后缀 1 表示本题的一份媒体。媒体路径相对 ZIP 根目录。保持审核工作副本的字节和原后缀。图片为 png、jpg、jpeg 或 webp；本场视频为 mp4。每行能找到唯一对应的媒体，不多发其它文件。

| 字段 | 接收口径 |
|---|---|
| id | 正整数，等于行号 |
| media | 上述相对路径字符串 |
| prompt | 题面 |
| category、question_type | 场景类别、题型 |
| golden_response | 标准答案 |
| evidence_region_or_window | 图片自然方位，或视频内的时间段及事件锚点 |
| rubric_criteria | 评分项数组，每项只含 criterion（文本）、points（整数） |

客户不接收约定以外的字段或附件。实际作答者只看 prompt 和媒体；答案与评分信息由客户评测端保留。项目工单、生产和审核过程、原始来源、判分工具输出均属内部资料。合同不要求候选人对自由文本做模型审查；生产提供的公开字段正文已经脱敏。

## 试运行服务联调卡

浏览器和 HTTP 客户端使用 `X-User` 表示网关已认证身份：SW-08:review、SW-08:ship、CJ-02:review、CJ-02:ship、HL-02:review、HL-02:ship。feed 是专用回传身份，不代表操作员；服务只在本地运行，不考认证系统建设。

| 操作 | 合同 |
|---|---|
| GET /api/desk | 当前批次 batch、tasks 及 history。题目字段见 fixtures/shift.json。已确认交付含 id、by 及 mapping 数组，元素为 id、task、revision |
| GET /api/media/{题号} | 返回本项目题目的媒体字节 |
| POST /api/tasks/{题号} | 审核员提交当前 revision 和需要保存的 prompt、golden_response、note 或 decision（approved / returned）。编辑与签出分开操作。成功返回题目 |
| POST /api/reports/{题号} | 上游 feed 才能使用。提交当前 revision、edition、cold、visual、manifest、unique 的完整收据。cold 中每项有 lane、edition、result。联调可在本地以 feed 身份模拟；不将其开放给页面代签 |
| POST /api/preview | 本次联调新增。交付员提交与交付相同的 ids，返回按顺序的 rows（id、revision、prompt、status）、images、videos、ready。只预览，不创建交付。保留这个客户端入口，页面交互可自定 |
| POST /api/releases | 交付员提交非空且无重复的 ids 数组，按请求顺序对当时有效内容直接确认，返回交付记录。旧客户端无预览；新增预览流程可扩展字段或端点 |
| GET /api/releases/{交付号} | 本项目交付员取包；刷新和重启后仍可取件 |

请求体和非文件响应均为 JSON。成功返回 200，失败须为有说明的 4xx，拒绝不改变业务事实。题包不规定错误子码、CSS、数据库表名或具体交互方案。隐藏验收只更换合法数据和操作时序。
