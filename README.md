# VernexAI笔试平台 · A1 退货入库

**领取后 24 小时，只交一个完整仓库 ZIP。** 请先阅读 [A1 题目与验收说明](statement.md)，正文要求与验收口径均以 `statement.md` 为准；工具、Hook 和套件规则见 [考生须知](docs/candidate-rules.md)。三种客户端的项目 Hook 已预置但默认不记录，[授权与自检](exam/HOOKS.md) 自愿，缺日志不扣分。

## 第一次运行

使用 Python 3.12、Node.js 22+ 和新建的 Python 虚拟环境。在仓库根目录执行：

    python -m pip install -r requirements.lock
    npm ci --ignore-scripts
    node app/build.cjs
    python -m uvicorn app.main:app

访问 http://127.0.0.1:8000/。改 TSX 后重新构建。另开终端运行 python -m pytest tests/public。默认地址可通过 RETURNS_URL 修改。启动时从 fixtures/warehouse.sql 和 business.sql 创建 returns.sqlite；设置 RETURNS_DB 为新文件可从空库重来。无需真实账号、模型或外部服务。

## 先试一次旧系统

选 east-support 查东仓 R17：B 可退 4、R 可退 1。切换 west-support 看到不同的 R17。东仓 R02 是要保留的旧结单。再用 east-receiver 在一份临时库试整行入库，观察库存变化。你的任务是替换这种会提前放货的写入方式。登记预报到仓不等于实收或可售。

账号由仓库名 `east` 或 `west`、连字符与角色名拼接而成，收货角色为 `receiver` 与 `receiver2`，质检角色为 `qc` 与 `qc2`，客服角色为 `support`，例如 `east-qc`。API 用 `X-User` 请求头模拟已认证身份，时间使用 UTC 秒。样本包括跨仓同号、同包多行、分箱、超额尝试和旧流水，另有 `RK01` 至 `RK16` 业务单。订单和操作均为合成，商品行宽与数量参考 [Online Retail II](https://doi.org/10.24432/C5CG6D) 冲销单据统计，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，转换口径见 `fixtures/profile.json`。

## 交付前

1. 在 `app/` 交付产品，用 `tests/candidate/` 证明核心库存、并发与幂等逻辑可靠，并在此处补上按角色操作的复现步骤。验收无外网，只用 [预装清单](exam/manifest.json)。
2. 在 candidate-agent/AGENTS.md 留下可给新 Agent 复用的工作方法。与根规则分开。另取干净原仓、开新会话做 [公开练习 P0](practice/P0.md)，不要把练习实现写进正卷。
3. 关闭服务，检查隐私和限额，排除 node_modules、.venv、数据库和凭据。完整仓库保留隐藏配置；可运行 python pack.py 在父目录生成提交 ZIP。无需 Git 推送、日志上传或另交报告。
