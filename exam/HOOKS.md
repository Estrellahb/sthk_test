# 协作记录可选，默认关闭

不录也能答题、交卷；没有记录不扣分。选择记录时，先检查本仓的配置与 exam/record.py，
在项目根目录运行 `python exam.py record-on`，再用受信任的客户端打开这个目录，新建本场专用会话。
仅使用 Python 3.12 标准库。Codex 使用已克隆的 Git 仓库，Windows 和 Antigravity 请从仓根启动。
授权只适用于此副本。停录请运行 `python exam.py record-off` 或停用项目钩子。

记录器只收取项目 Hook 在标准输入中提供的可见事件，不读客户端历史、外部转录或私有 Skill。
有些版本不提供原话或最终答复（尤其是 Antigravity）；缺项会标记，不把模型调用当成回复。
不要在考试会话中输入密钥。工具只留命令、路径和有限的可见结果，不保存私有工具返回正文。
上传前请检查并脱敏 exam-evidence/events.jsonl，删除其余本地记录、授权标记和练习报告。

想自检时，请按 docs/candidate-rules.md 的示例提示操作。先确保 practice/probe.txt 为空；
看到 WAIT 后再写练习码并检查 PASS。练习数据单独保存，查看 exam-evidence/selfcheck.md 的缺项提示。
若客户端没有给出足够事件、无法授权或工具不兼容，请直接继续作答。
