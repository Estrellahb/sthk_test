"""Deterministic JSON packaging and integrity checks, independent of eligibility."""
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory


def _inventory(manifest: dict) -> set[str]:
    expected = {"manifest.json"}
    seen = set()
    for group in ("positives", "negatives"):
        rows = manifest["exported"][group]
        if group == "negatives" and rows and not manifest["include_negatives"]:
            raise ValueError("negative records are disabled")
        for item in rows:
            key = item["run_id"]
            if not re.fullmatch(r"[a-zA-Z0-9_-]+", key) or key in seen:
                raise ValueError("invalid run ID")
            seen.add(key)
            if item["path"] != f"{group}/{key}.json":
                raise ValueError("invalid example path")
            expected.add(item["path"])
    return expected


def _checksums(root: Path, files: set[str]) -> str:
    return "".join(
        f"{sha256((root / name).read_bytes()).hexdigest()}  {name}\n"
        for name in sorted(files)
    )


def verify(root: Path) -> dict:
    """Validate the delivered tree, not just the files named by the caller."""
    if root.is_symlink() or not root.is_dir():
        raise ValueError("expected a package directory")
    contents = list(root.rglob("*"))
    if any(p.is_symlink() for p in contents):
        raise ValueError("unexpected link")
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    expected = _inventory(manifest)
    paths = {p.relative_to(root).as_posix() for p in contents}
    dirs = {str(Path(name).parent) for name in expected} - {"."}
    if paths != expected | dirs | {"checksums.sha256"}:
        raise ValueError("file inventory does not match manifest")
    checks = (root / "checksums.sha256").read_bytes()
    if checks != _checksums(root, expected).encode("ascii"):
        raise ValueError("package checksum mismatch")
    return manifest


def publish(out: Path, manifest: dict, files: dict[str, dict]) -> None:
    expected = _inventory(manifest)
    if set(files) != expected - {"manifest.json"}:
        raise ValueError("payload does not match manifest")
    destination = out / "exports"
    if destination.exists():
        verify(destination)
    with TemporaryDirectory(dir=out) as staging:
        new = Path(staging) / "next"
        old = Path(staging) / "previous"
        for path, payload in {"manifest.json": manifest, **files}.items():
            target = new / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True,
                                         indent=2) + "\n", encoding="utf-8", newline="\n")
        (new / "checksums.sha256").write_bytes(_checksums(new, expected).encode("ascii"))
        verify(new)
        if destination.exists():
            destination.rename(old)
        try:
            new.rename(destination)
        except OSError:
            if old.exists():
                old.rename(destination)
            raise
