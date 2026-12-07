"""派单前预检门禁：校验 Approved 任务单的依赖、允许修改文件与考卷完整性。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent


def parse_frontmatter(text: str) -> dict[str, object]:
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return {}
    lines = text.splitlines()
    end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), -1)
    if end_idx == -1:
        return {}
    data: dict[str, object] = {}
    cur_list_key: str | None = None
    for raw in lines[1:end_idx]:
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if cur_list_key and line.lstrip().startswith("- "):
            lst = data.setdefault(cur_list_key, [])
            if isinstance(lst, list):
                lst.append(line.lstrip()[2:].strip().strip("'\""))
            continue
        cur_list_key = None
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        key, val = k.strip(), v.strip()
        if val == "":
            data[key] = []
            cur_list_key = key
        elif val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            data[key] = [x.strip().strip("'\"") for x in inner.split(",") if x.strip()] if inner else []
        elif val.isdigit():
            data[key] = int(val)
        else:
            data[key] = val.strip("'\"")
    return data


def _parse_status(text: str) -> str:
    for line in text.splitlines()[:25]:
        if m := re.search(r"\*\*状态\*\*[：:]\s*([^\s（(]+)", line):
            return m.group(1).strip()
        if m2 := re.search(r"Status\s*:\s*([A-Za-z_-]+)", line, re.IGNORECASE):
            return m2.group(1).strip()
    return ""


def _dep_is_done(dep: str, backlog_dir: Path) -> bool:
    matches = sorted(backlog_dir.glob(f"{dep}*.md"))
    if not matches:
        return False
    return _parse_status(matches[0].read_text(encoding="utf-8", errors="replace")).lower() == "done"


def check_ticket(ticket_path: Path, root: Path = ROOT) -> tuple[bool, list[str]]:
    if not ticket_path.is_file():
        return False, [f"MISSING_FILE: {ticket_path}"]
    text = ticket_path.read_text(encoding="utf-8", errors="replace")
    errors: list[str] = []
    if _parse_status(text).lower() != "approved":
        errors.append(f"STATUS_NOT_APPROVED: {ticket_path.name}")
    fm = parse_frontmatter(text)
    for dep in (fm.get("depends_on") if isinstance(fm.get("depends_on"), list) else []):
        if not _dep_is_done(str(dep), root / "docs" / "backlog"):
            errors.append(f"DEP_NOT_DONE: {dep}")
    allowed = fm.get("allowed_files") if isinstance(fm.get("allowed_files"), list) else []
    max_files = fm.get("max_files")
    if isinstance(max_files, int) and len(allowed) > max_files:
        errors.append(f"TOO_MANY_FILES: {len(allowed)} > max_files({max_files})")
    if "TC-01" not in text:
        errors.append("MISSING_TEST_SPEC: 未包含 TC-01 考卷")
    if "<!-- ZCODE_PROMPT_START -->" in text and "<!-- ZCODE_PROMPT_END -->" not in text:
        errors.append("MALFORMED_PROMPT_BLOCK: 缺少 ZCODE_PROMPT_END")
    return len(errors) == 0, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="检查 Approved 任务单是否具备派单条件")
    parser.add_argument("ticket")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    ok, errors = check_ticket(ROOT / args.ticket)
    if args.json:
        print(json.dumps({"ok": ok, "errors": errors}, ensure_ascii=False))
    else:
        print(f"[PASS] {args.ticket} 具备派单条件" if ok else f"[FAIL] {args.ticket}: " + "; ".join(errors))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
