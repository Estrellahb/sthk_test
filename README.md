# A2 · 这 500 道题，今晚还能用多少？

**VernexAI 全栈 / AI Coding　·　松湾交付事故　·　24 小时**

先读[现场交接](statement.md)与[待审 PR-28](docs/PR-28.md)。仓库包含可运行工作台和合成的历史业务材料。仅在本机使用。

| 入口 | 内容 |
|---|---|
| [值班手册](docs/operations.md) | 生产、复核和交付口径 |
| [客户收件合同](docs/contract.md) | ZIP、业务客户端 |
| [事故联调卡](docs/incident.md) | 资料索引与系统间交换格式 |
| [交卷与评分](docs/candidate-rules.md) | 可改范围、时间和验收 |
| [协作约定](AGENTS.md) | 本场记录默认关闭，不影响成绩 |

### 接班

Python 3.12、Node.js 22+、Chrome 或 Edge。在仓根激活自己的 Python 虚拟环境，首次准备：

    python -m pip install -r requirements.lock
    npm ci --ignore-scripts
    python prepare.py
    node app/build.cjs
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

打开 http://127.0.0.1:8000/ ，右上角切换岗位。前端改动后重新构建。原始材料展开到 case/，日常写入 a2.sqlite；切换环境变量 A2_DB 到新的文件名并重启可独立演练。不要改动 case/。所有身份都是本机模拟网关，不要向公网开放。

- 公开测试：`python -m pytest tests/public`，每个用例使用独立工作库。
- 收件：`python tools/customer_verify.py HSS_Delivery.zip`。只核对结构，不替客户判断业务事实。
- 交卷：`python pack.py`。仅交工程，考务端恢复现场。不要上传到公共仓。
