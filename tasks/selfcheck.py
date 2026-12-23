"""公开样例隔离自检。默认只读配置，--docker 仅使用本机已有基础镜像。"""
import argparse
import io
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory
import tomllib
from uuid import uuid4

from .writer import TEMPLATE, write_task

BASE = "python:3.12.12-slim-bookworm"
USER = "10001:10001"
DOCKERFILES = {
    "environment": [f"FROM {BASE}", "WORKDIR /app",
                    f"RUN mkdir /app/output && chown {USER} /app/output",
                    "COPY data/ /app/data/", f"USER {USER}"],
    "tests": [f"FROM {BASE}", "WORKDIR /app", f"USER {USER}"],
}


def require(cond, message):
    if not cond:
        raise ValueError(message)


def static_check(root: Path = TEMPLATE):
    for path in [root, *root.rglob("*")]:
        require(not path.is_symlink() and not getattr(path, "is_junction", lambda: False)(),
                f"模板不允许链接: {path}")
    for role, expected in DOCKERFILES.items():
        lines = (root / role / "Dockerfile").read_text("utf-8").splitlines()
        require([s.strip() for s in lines if s.strip()] == expected, f"{role}: 构建指令不在白名单")
    spec = tomllib.loads((root / "task.toml").read_text("utf-8"))
    require(set(spec) == {"schema_version", "artifacts", "task", "agent", "environment", "verifier"}
            and spec["schema_version"] == "1.4"
            and spec["artifacts"] == ["/app/output"], "只允许采集 /app/output")
    require(set(spec["task"]) == {"name", "description"} and spec["agent"] == {"timeout_sec": 60},
            "任务信息或超时参数不符")
    limits = {"cpus": 1, "memory_mb": 256, "network_mode": "no-network", "workdir": "/app"}
    require(spec["environment"] == limits and spec["verifier"] == {
        "timeout_sec": 30, "environment_mode": "separate",
        "network_mode": "no-network", "environment": limits}, "隔离模式或资源限制不符")


def docker(*args, data=None, timeout=45):
    result = subprocess.run(["docker", *args], input=data, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", "replace").strip())
    return result.stdout


def build_context(task: Path) -> bytes:
    files = {"Dockerfile", "data/power_curves.png", "data/meters.csv"}
    env = task / "environment"
    require({p.relative_to(env).as_posix() for p in env.rglob("*") if p.is_file()} == files,
            "构建上下文含额外文件")
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as archive:
        for key in sorted(files):
            raw = (env / key).read_bytes()
            info = tarfile.TarInfo(key)
            info.size = len(raw)
            info.mode = 0o444
            archive.addfile(info, io.BytesIO(raw))
    return buf.getvalue()


PROBE = """
import os, sys
from pathlib import Path
assert os.getuid() == 10001
assert set(os.listdir('/sys/class/net')) == {'lo'}
assert not Path('/var/run/docker.sock').exists()
assert not Path('/tests').exists()
assert set(os.listdir('/app/data')) == {'power_curves.png','meters.csv'}
for p in Path('/app/data').iterdir():
    assert p.read_bytes() and not os.access(p, os.W_OK)
p = Path('/app/output/result.json')
p.write_bytes(sys.stdin.buffer.read())
sys.stdout.buffer.write(p.read_bytes())
"""
JUDGE = """
from pathlib import Path
import subprocess, sys
Path('/app/output/result.json').write_bytes(sys.stdin.buffer.read())
subprocess.run(['sh','/tests/test.sh'], check=True)
print(Path('/logs/verifier/reward.txt').read_text().strip())
"""


def docker_check(task: Path):
    static_check(task)
    docker("image", "inspect", BASE)
    name = "campus-check-" + uuid4().hex[:12]
    tag = name + ":temporary"
    print(f"临时镜像 {tag}，容器 {name}-answer / {name}-judge", flush=True)
    opts = ["--rm", "-i", "--read-only", "--network=none", "--user", USER,
            "--pids-limit=32", "--memory=256m", "--cpus=1", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--tmpfs", "/app/output:rw,noexec,mode=1777"]
    try:
        docker("build", "--pull=false", "--network=none", "-t", tag, "-", data=build_context(task))
        user = docker("image", "inspect", "-f", "{{.Config.User}}", tag).decode().strip()
        require(user == USER, "构建用户不符")
        history = docker("history", "--no-trunc", "--format", "{{.CreatedBy}}", tag)
        require(b"truth.json" not in history and b"/tests/" not in history, "镜像层包含判分材料")
        artifact = docker("run", *opts, "--name", name + "-answer", tag, "python", "-B", "-c",
                          PROBE, data=b'{"channel":"P","value":2}')
        score = docker("run", *opts, "--name", name + "-judge",
                       "--tmpfs", "/logs/verifier:rw,noexec,mode=1777",
                       "--mount", f"type=bind,source={task / 'tests'},target=/tests,readonly",
                       BASE, "python", "-B", "-c", JUDGE, data=artifact)
        require(score.strip() == b"1", "公开正确解未通过独立判分")
    finally:
        for role in ("answer", "judge"):
            container = name + "-" + role
            if docker("ps", "-aq", "--filter", f"name=^/{container}$").strip():
                docker("rm", "-f", container)
        if docker("image", "ls", "-q", tag).strip():
            docker("image", "rm", tag)
        require(not docker("ps", "-aq", "--filter", f"name={name}").strip()
                and not docker("image", "ls", "-q", tag).strip(), f"仍有资源: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docker", action="store_true")
    args = parser.parse_args()
    static_check()
    print("模板静态检查通过")
    if args.docker:
        from pipeline.public import demo_item
        with TemporaryDirectory() as tmp:
            task = Path(tmp) / "sample"
            write_task(task, demo_item("sample"))
            docker_check(task)
        print("隔离与样例判分通过，临时资源已回收")


if __name__ == "__main__":
    main()
