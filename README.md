# A2 · 这批数据能发给客户吗？

**VernexAI 技术笔试 · 全栈 / AI Coding**　｜　24 小时，分两次交付　｜　可使用任意 AI 工具

先看[值班任务](statement.md)和[待审 PR](docs/PR-17.md)，再按需查阅[现场手册](docs/operations.md)、[客户收件合同](docs/contract.md)和[交卷说明](docs/candidate-rules.md)。工作台使用合成图题、视频题和离线上游记录，没有真实客户数据，不调用模型。所有时间以发题方的本场通知为准。

### 运行本地工作台

在独立目录使用 Python 3.12、Node.js 22+ 和 Chrome / Edge。先激活自己的虚拟环境。

    python -m pip install -r requirements.lock
    npm ci --ignore-scripts
    node app/build.cjs
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

打开 http://127.0.0.1:8000/ ，右上角切换松湾或澄江的审核员、交付员。点题号看素材。试用从松湾选择一批已经过审的题、交付，再进入交付记录下载 ZIP。前端修改后重新构建。

另开终端运行 `python -m pytest tests/public`。测试自带临时数据库。首次访问工作台从 fixtures/shift.json 载入演示数据，默认库为 a2.sqlite；换到一个新的 `A2_DB` 文件并重启即可单独练习。演示身份只供本机使用，不要将服务暴露到公网。

### 协作与提交

[AGENTS.md](AGENTS.md) 约定本场协作方式。记录默认关闭，缺记录不影响分数。完整仓库在根目录运行 `python pack.py` 打包，个人交卷 ZIP 与客户数据 ZIP 是两个不同文件。

本仓提供试运行服务；发题与锁卷由考务端管理。无需上传到公共 Git 仓、开真实合并请求或向真实客户发件。
