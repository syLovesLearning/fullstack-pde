"""通过本地 ZCode CLI 无头调用执行 Approved 微单，并汇总 execution_report.md 状态。"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ZCODE_CJS = Path(r"D:\Program Files\ZCode\resources\glm\zcode.cjs")
DOC_PROMPT_RE = re.compile(r"<!--\s*ZCODE_PROMPT_START\s*-->(.*?)<!--\s*ZCODE_PROMPT_END\s*-->", re.DOTALL)


def _find_ticket(ticket: str) -> Path:
    backlog = ROOT / "docs" / "backlog"
    matches = sorted(backlog.glob(f"{ticket}*.md"))
    if not matches:
        raise FileNotFoundError(f"未找到任务单: docs/backlog/{ticket}*.md")
    return matches[0]


def _build_prompt(ticket: str, ticket_path: Path, base_branch: str = "") -> str:
    rel = ticket_path.relative_to(ROOT).as_posix()
    branch = f"fix/{ticket_path.stem}" if ticket_path.stem.startswith("fix-") else f"feat/{ticket_path.stem}"
    prefix = (
        f"【集成分支约束】当前已位于集成分支 `{base_branch}`，严禁切回 `main`，请直接从当前 `HEAD` 切出 `{branch}`；"
        "禁止调用 `TodoWrite` 与单独探测类 `Bash`。\n\n"
        if base_branch
        else ""
    )
    text = ticket_path.read_text(encoding="utf-8", errors="replace")
    m = DOC_PROMPT_RE.search(text)
    if m and m.group(1).strip():
        return prefix + "已通过自动派单校验：跳过握手回执，直接按以下施工提示词执行：\n\n" + m.group(1).strip()
    return prefix + (
        f"请严格按 AGENTS.md 执行 {ticket}（禁止调用 `TodoWrite` 与单独探测类 `Bash`）：\n"
        f"1. 读取 AGENTS.md、docs/CODE_INDEX.md、docs/PITFALLS.md 与 {rel}，切出 {branch}。\n"
        f"2. 按 {rel} 第 2~3 节契约改码并写考卷。\n"
        f"3. 运行 python scripts/verify.py。\n"
        f"4. 先写 .agent-bus/execution_report.md 并运行 python pack_review.py，最后将 {rel} 改为 InReview 并运行 python scripts/poll_task.py --unlock。"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="调用本地 ZCode CLI 执行指定 Approved 微单")
    parser.add_argument("--ticket", required=True)
    parser.add_argument("--base", default="")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()

    zcode_cjs = Path(os.getenv("ZCODE_CJS", str(DEFAULT_ZCODE_CJS)))
    if not zcode_cjs.is_file():
        print(f"[ERROR] 未找到 ZCode CLI: {zcode_cjs}", file=sys.stderr, flush=True)
        return 2

    ticket_path = _find_ticket(args.ticket)
    prompt = _build_prompt(args.ticket, ticket_path, base_branch=args.base)
    bus_dir = ROOT / ".agent-bus"
    bus_dir.mkdir(parents=True, exist_ok=True)
    run_log = bus_dir / "zcode_run.log"

    print(f"[run_zcode] 启动 ZCode CLI 执行 {ticket_path.name} (timeout={args.timeout}s)...", flush=True)
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    env.setdefault("ZCODE_BUILTIN_PROVIDER_CONFIG_FILE", r"D:\Program Files\ZCode\resources\config\provider\zcode-builtin.json")
    env.setdefault("ZCODE_PERSONAL_PROVIDER_CONFIG_FILE", str(Path.home() / ".zcode" / "v2" / "provider_config.json"))

    proc = subprocess.Popen(
        ["node", str(zcode_cjs), "-p", prompt, "--cwd", str(ROOT), "--mode", "yolo", "--no-color"],
        cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", bufsize=1,
    )

    def _pump(log_fp) -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            print(line, end="", flush=True)
            log_fp.write(line)

    with run_log.open("w", encoding="utf-8") as log_fp:
        reader = threading.Thread(target=_pump, args=(log_fp,), daemon=True)
        reader.start()
        try:
            rc = proc.wait(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            rc = 124
            print(f"\n[TIMEOUT] ZCode CLI 超过 {args.timeout}s 已终止", file=sys.stderr, flush=True)
        reader.join(timeout=5)

    report = bus_dir / "execution_report.md"
    status_line = next((l for l in report.read_text(encoding="utf-8", errors="replace").splitlines() if l.startswith("STATUS:")), "STATUS: UNKNOWN") if report.is_file() else "STATUS: NO_REPORT"
    print(f"\n[run_zcode] 退出码={rc} | {status_line}", flush=True)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
