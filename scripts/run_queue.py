"""无头串行队列调度器：按顺序逐单派发给全新 ZCode CLI，门禁通过后合入目标分支并推进下一单。"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
BACKLOG = ROOT / "docs" / "backlog"
REPORT = ROOT / ".agent-bus" / "execution_report.md"


def _run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    res = subprocess.run(cmd, cwd=ROOT, text=True, encoding="utf-8", errors="replace")
    if check and res.returncode != 0:
        raise RuntimeError(f"命令失败 ({res.returncode}): {' '.join(cmd)}")
    return res


def _git_out(args: list[str]) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8", errors="replace").strip()


def _find_ticket(prefix: str) -> Path:
    matches = sorted(BACKLOG.glob(f"{prefix}*.md"))
    if not matches:
        raise FileNotFoundError(f"未找到任务单: docs/backlog/{prefix}*.md")
    return matches[0]


def _set_status(ticket_path: Path, new_status: str) -> None:
    text = ticket_path.read_text(encoding="utf-8", errors="replace")
    updated = re.sub(r"(\*\*状态\*\*[：:]\s*)[^\s\r\n]+", rf"\1{new_status}", text, count=1)
    ticket_path.write_text(updated, encoding="utf-8")


def _ensure_branch(branch: str) -> None:
    exists = subprocess.run(["git", "rev-parse", "--verify", branch], cwd=ROOT, capture_output=True).returncode == 0
    _run(["git", "checkout", branch] if exists else ["git", "checkout", "-b", branch, "main"])


def _report_passed() -> bool:
    if not REPORT.is_file():
        return False
    first_lines = [l.strip().upper() for l in REPORT.read_text(encoding="utf-8", errors="replace").splitlines()[:5]]
    status_line = next((l for l in first_lines if l.startswith("STATUS:")), "")
    if not status_line or any(bad in status_line for bad in ("FAIL", "BLOCKED", "ESCALATE", "ERROR", "RUNNING", "IDLE")):
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="串行执行多张 ZCode 任务单并合入目标分支")
    parser.add_argument("--tickets", nargs="+", required=True)
    parser.add_argument("--integration-branch", default="main")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()

    py = sys.executable
    _ensure_branch(args.integration_branch)

    for ticket in args.tickets:
        tp = _find_ticket(ticket)
        rel = tp.relative_to(ROOT).as_posix()
        print(f"\n========== [QUEUE] 开始执行 {tp.name} ==========", flush=True)
        _set_status(tp, "Approved")
        _run(["git", "add", rel])
        if _git_out(["diff", "--cached", "--name-only"]):
            _run(["git", "commit", "-m", f"chore({ticket}): approve for queue"])

        _run([py, "scripts/poll_task.py", "--unlock"])
        _run([py, "scripts/check_ticket_ready.py", rel])
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text("STATUS: RUNNING\nFAILED_GATES: []\nCHANGED_FILES: []\n", encoding="utf-8")

        base_arg = args.integration_branch if args.integration_branch != "main" else ""
        rc = _run([py, "scripts/run_zcode.py", "--ticket", ticket, "--base", base_arg, "--timeout", str(args.timeout)], check=False).returncode
        if rc != 0 or not _report_passed():
            print(f"[QUEUE_STOP] {ticket} 执行失败或未通过 (rc={rc})", file=sys.stderr, flush=True)
            return 1

        _run([py, "scripts/verify.py"])
        cur_branch = _git_out(["branch", "--show-current"])
        if _git_out(["status", "--porcelain", "-uno"]) or _git_out(["ls-files", "--others", "--exclude-standard", "backend/", "frontend/", "docs/"]):
            _run(["git", "add", "-u"])
            for untracked in _git_out(["ls-files", "--others", "--exclude-standard", "backend/", "frontend/", "docs/"]).splitlines():
                if untracked.strip():
                    _run(["git", "add", untracked.strip()])
            if _git_out(["diff", "--cached", "--name-only"]):
                _run(["git", "commit", "-m", f"feat({ticket}): implement and pass verify"])

        if cur_branch != args.integration_branch:
            _run(["git", "checkout", args.integration_branch])
            _run(["git", "merge", "--no-ff", cur_branch, "-m", f"merge: {cur_branch} into {args.integration_branch}"])
            _run(["git", "branch", "-D", cur_branch])

        _set_status(tp, "Done")
        idx_path = BACKLOG / "INDEX.md"
        if idx_path.is_file():
            idx_txt = idx_path.read_text(encoding="utf-8", errors="replace").replace(f"`{tp.name}` | Approved", f"`{tp.name}` | Done")
            idx_path.write_text(idx_txt, encoding="utf-8")
            _run(["git", "add", "docs/backlog/INDEX.md"])
        _run(["git", "add", rel])
        if _git_out(["diff", "--cached", "--name-only"]):
            _run(["git", "commit", "-m", f"chore({ticket}): mark Done on {args.integration_branch}"])
        _run([py, "scripts/poll_task.py", "--unlock"])
        print(f"========== [QUEUE] {tp.name} 已验收合入 {args.integration_branch} ==========", flush=True)

    print(f"\n[QUEUE_ALL_DONE] 全部 {len(args.tickets)} 单已完成并合入 {args.integration_branch}！", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
