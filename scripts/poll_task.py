"""ZCode 零 Token 领单哨兵 + UserPromptSubmit Hook（合并版）。

CLI 模式：
- python scripts/poll_task.py [--json] [--ttl 1200]
- python scripts/poll_task.py --unlock
- python scripts/poll_task.py --halt NO_TOKEN

Hook 模式（ZCode UserPromptSubmit）：
- python scripts/poll_task.py --hook
  1. `code` 开头 → 静默阻断 {"decision": "block", "reason": ""}
  2. 包含 `___执行PDE工单___` 或 `___根据文档准备继续开发___` → 扫描 Approved 任务
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
BACKLOG_DIR = ROOT / "docs" / "backlog"
LOCK_FILE = ROOT / ".agent-bus" / "zcode_running.lock"
HALT_FILE = ROOT / ".agent-bus" / "zcode_halted.flag"

STOP_PREFIX_RE = re.compile(r"^code\b", re.IGNORECASE)
PDE_DEV_TOKEN = "___执行PDE工单___"
DOC_DEV_TOKEN = "___根据文档准备继续开发___"
DOC_PROMPT_RE = re.compile(r"<!--\s*ZCODE_PROMPT_START\s*-->(.*?)<!--\s*ZCODE_PROMPT_END\s*-->", re.DOTALL)


def _parse_status(text: str) -> str:
    for line in text.splitlines()[:25]:
        if m := re.search(r"\*\*状态\*\*[：:]\s*([^\s（(]+)", line):
            return m.group(1).strip()
        if m2 := re.search(r"Status\s*:\s*([A-Za-z_-]+)", line, re.IGNORECASE):
            return m2.group(1).strip()
    return ""


def find_approved_tickets() -> list[dict[str, str]]:
    if not BACKLOG_DIR.is_dir():
        return []
    found: list[dict[str, str]] = []
    for fp in sorted(BACKLOG_DIR.glob("*.md")):
        if fp.name in ("INDEX.md", "_TEMPLATE.md"):
            continue
        text = fp.read_text(encoding="utf-8", errors="replace")
        status = _parse_status(text)
        if status.lower() == "approved":
            title = text.splitlines()[0].lstrip("# ").strip() if text.splitlines() else fp.stem
            prefix = fp.stem.split("-", 1)[0].split("_", 1)[0]
            branch = f"fix/{fp.stem}" if fp.name.startswith("fix-") else f"feat/{fp.stem}"
            found.append({"ticket": prefix, "title": title, "path": fp.relative_to(ROOT).as_posix(), "branch": branch, "status": status})
    return found


def _read_lock() -> dict:
    if not LOCK_FILE.is_file():
        return {}
    try:
        data = json.loads(LOCK_FILE.read_text(encoding="utf-8", errors="replace"))
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass
    return {"started_at": int(LOCK_FILE.stat().st_mtime), "attempts": 1}


def _write_lock(approved: list[dict[str, str]], attempts: int) -> None:
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOCK_FILE.write_text(
        json.dumps({"started_at": int(time.time()), "attempts": attempts, "tickets": [t["ticket"] for t in approved]}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _halt(reason: str) -> tuple[int, str]:
    HALT_FILE.parent.mkdir(parents=True, exist_ok=True)
    HALT_FILE.write_text(json.dumps({"reason": reason, "halted_at": int(time.time())}, ensure_ascii=False), encoding="utf-8")
    LOCK_FILE.unlink(missing_ok=True)
    return 20, f"[ZCODE_HALTED:{reason}] 触发熔断保护，请人工检查后运行 --unlock 恢复。"


def poll_once(ttl: int, acquire_lock: bool = False) -> tuple[int, dict]:
    if HALT_FILE.is_file():
        return 20, {"has_task": False, "msg": f"[ZCODE_HALTED] {HALT_FILE.read_text(encoding='utf-8', errors='replace')}"}
    approved = find_approved_tickets()
    if not approved:
        return 0, {"has_task": False, "tickets": [], "msg": "[IDLE] 无待执行的 Approved 需求。"}
    if LOCK_FILE.is_file():
        lock = _read_lock()
        elapsed = time.time() - float(lock.get("started_at", 0))
        if elapsed < ttl:
            return 30, {"has_task": False, "tickets": approved, "msg": f"[BUSY] 已有任务运行中（{int(elapsed)}s/{ttl}s）"}
        attempts = int(lock.get("attempts", 1))
        if attempts >= 2:
            code, msg = _halt("MAX_RETRIES_TIMEOUT")
            return code, {"has_task": False, "msg": msg}
        if acquire_lock:
            _write_lock(approved, attempts + 1)
    elif acquire_lock:
        _write_lock(approved, 1)
    return 10, {"has_task": True, "tickets": approved}


def _format_poll_text(data: dict) -> str:
    lines = ["[HAS_TASK] 发现待执行需求："]
    for t in data.get("tickets", []):
        lines.append(f"  TICKET: {t['ticket']} | {t['path']} | branch={t['branch']}")
    return "\n".join(lines)


def _extract_ticket_prompts(tickets: list[dict[str, str]]) -> str:
    blocks: list[str] = []
    for t in tickets:
        doc_path = ROOT / t["path"]
        if not doc_path.is_file():
            continue
        pm = DOC_PROMPT_RE.search(doc_path.read_text(encoding="utf-8", errors="replace"))
        if pm and pm.group(1).strip():
            blocks.append(pm.group(1).strip())
    return "\n\n---\n\n".join(blocks)


def _build_pde_instruction(poll_text: str) -> str:
    return (
        "【UserPromptSubmit Hook 覆盖指令】\n"
        f"项目路径：`{ROOT}`\n\n{poll_text}\n\n"
        "严格按 AGENTS.md 流水线施工（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读/写尽量并发）：\n"
        "1. 【并发冷启动】并发读取 AGENTS.md、docs/CODE_INDEX.md、docs/PITFALLS.md、上述任务单及准入文件，并从 `main` 切出任务单指定分支。\n"
        "2. 【并发改码 + 写考卷】严格按任务单契约修改源码（新文件 <= 200 行）并编写考卷测试；严禁改动红线外文件与历史测试。\n"
        "3. 【一次门禁 + 2 轮熔断】直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败写入 `ESCALATE_TO_LARGE_MODEL`。\n"
        "4. 【报告 + 打包 + 状态回写 + 解锁】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。"
    )


def _run_hook(ttl: int) -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        return 0
    prompt = payload.get("prompt")
    if not isinstance(prompt, str):
        return 0
    if STOP_PREFIX_RE.match(prompt.lstrip()):
        print(json.dumps({"decision": "block", "reason": ""}))
        return 0
    if not (DOC_DEV_TOKEN in prompt or PDE_DEV_TOKEN in prompt):
        return 0

    code, data = poll_once(ttl, acquire_lock=True)
    if code == 10:
        poll_text = _format_poll_text(data)
        extracted = _extract_ticket_prompts(data.get("tickets", []))
        ctx = (
            f"【UserPromptSubmit Hook 校验通过 — 跳过握手直接进入开发】\n"
            f"检测到待开发文档（项目路径：`{ROOT}`）：\n\n{poll_text}\n\n{extracted}\n\n"
            "收尾注意：正常完成请运行 `python scripts/poll_task.py --unlock`。"
        ) if extracted else _build_pde_instruction(poll_text)
        print(json.dumps({"continue": True, "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": ctx}}))
        return 0
    if code == 20:
        print(json.dumps({"decision": "block", "reason": data.get("msg", "[ZCODE_HALTED]")}))
        return 0
    print(json.dumps({"decision": "block", "reason": ""}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="检查是否有待执行的 Approved 需求")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--unlock", action="store_true")
    parser.add_argument("--halt", type=str, default="")
    parser.add_argument("--hook", action="store_true")
    parser.add_argument("--lock", action="store_true")
    parser.add_argument("--ttl", type=int, default=1200)
    args = parser.parse_args()

    if args.hook:
        return _run_hook(args.ttl)
    if args.halt:
        code, msg = _halt(args.halt)
        print(msg)
        return code
    if args.unlock:
        LOCK_FILE.unlink(missing_ok=True)
        HALT_FILE.unlink(missing_ok=True)
        print("[UNLOCKED] 已释放任务锁与熔断标志")
        return 0
    code, data = poll_once(args.ttl, acquire_lock=args.lock)
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else (_format_poll_text(data) if code == 10 else data.get("msg", "")))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
