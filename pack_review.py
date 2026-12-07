"""轻量审稿打包脚本（专供 Gemini Code Review）：仅打包 Git 变更/新增文件 + diff 补丁 + 关键索引。"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import subprocess
import zipfile

EXCLUDE_DIRS = {".venv", "venv", "node_modules", "__pycache__", ".git", ".pytest_cache", "dist", "build", "release", "logs"}
EXCLUDE_FILES = {".env", ".env.local", ".env.product", ".DS_Store", "Thumbs.db"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".pyd", ".log", ".zip"}


def _is_excluded(rel: Path) -> bool:
    return any(part in EXCLUDE_DIRS for part in rel.parts) or rel.name in EXCLUDE_FILES or rel.suffix.lower() in EXCLUDE_SUFFIXES


def _git_output(root: Path, args: list[str]) -> str:
    res = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return res.stdout if res.returncode == 0 else ""


def main() -> int:
    parser = argparse.ArgumentParser(description="打包轻量审稿 zip")
    parser.add_argument("--base", default="main")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    out_path = root.parent / f"{root.name}-review-{datetime.now().strftime('%m%d-%H%M')}.zip"
    files: list[Path] = []
    seen: set[Path] = set()

    def _add(p: Path) -> None:
        if p.is_file() and not _is_excluded(p.relative_to(root)) and p not in seen:
            seen.add(p)
            files.append(p)

    for line in _git_output(root, ["status", "--porcelain", "-uall"]).splitlines():
        if len(line) >= 4 and "D" not in line[:2]:
            raw = line[3:].strip().split(" -> ")[-1].strip().strip('"')
            _add(root / raw)
    for rel_str in _git_output(root, ["diff", "--name-only", f"{args.base}...HEAD"]).splitlines():
        if rel_str.strip():
            _add(root / rel_str.strip())
    for fixed in ("AGENTS.md", "docs/CODE_INDEX.md"):
        _add(root / fixed)

    diff_patch = _git_output(root, ["diff", args.base]) or _git_output(root, ["diff"])
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fp in files:
            zf.write(fp, fp.relative_to(root).as_posix())
        if diff_patch:
            zf.writestr("REVIEW_DIFF.patch", diff_patch)
    print(f"[完成] 轻量审稿包（含 {len(files)} 个文件）-> {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
