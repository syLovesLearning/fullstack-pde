"""跨平台统一门禁脚本（fullstack-pde）：PYTEST / TYPE_CHECK / FRONTEND_BUILD / FRONTEND_TEST / LINE_LIMIT / CODE_INDEX。"""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"

# 接入前存量超 200 行文件豁免（禁止继续往里堆功能，后续按需拆单消化）
LEGACY_LINE_EXEMPT = {
    "backend/src/api/pde.py",
    "backend/src/repositories/pde_repo.py",
    "backend/src/services/pde_ai_service.py",
    "frontend/src/App.vue",
    "frontend/src/components/AdminCanvas.vue",
    "frontend/src/components/BlockRenderer.vue",
    "frontend/src/components/CodegenPreviewModal.vue",
    "frontend/src/components/DemoPreviewModal.vue",
    "frontend/src/components/PageMenuSidebar.vue",
    "frontend/src/components/panels/BlockConfigPanel.vue",
    "frontend/src/components/panels/DomainModelPanel.vue",
    "frontend/src/types/pde.ts",
    "frontend/src/utils/actionRunner.ts",
    "frontend/src/utils/backendExporter.ts",
    "frontend/src/utils/frontendExporter.ts",
    "frontend/src/utils/mockApiEngine.ts",
    "frontend/src/utils/pdeOpsApplier.ts",
    "frontend/src/utils/schemaDiff.ts",
    "frontend/src/utils/schemaVersionDiff.ts",
    "frontend/src/views/PdeStudioView.vue",
    "frontend/src/views/SqlFieldImportView.vue",
    "frontend/src/views/VisionImportView.vue",
}


def _find_python() -> str:
    for cand in (BACKEND / ".venv" / "Scripts" / "python.exe", BACKEND / ".venv" / "bin" / "python"):
        if cand.is_file():
            return str(cand)
    return sys.executable


def _run(cmd: list[str] | str, cwd: Path, env: dict[str, str] | None = None) -> tuple[int, str]:
    merged_env = {**os.environ, **(env or {})}
    res = subprocess.run(
        cmd, cwd=cwd, env=merged_env, shell=isinstance(cmd, str),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return res.returncode, ((res.stdout or "") + "\n" + (res.stderr or "")).strip()


def _check_lines() -> tuple[bool, list[str]]:
    bad: list[str] = []
    for base, exts in ((BACKEND / "src", {".py"}), (FRONTEND / "src", {".ts", ".tsx", ".vue"})):
        if not base.is_dir():
            continue
        for fp in sorted(base.rglob("*")):
            if fp.is_file() and fp.suffix in exts:
                rel = fp.relative_to(ROOT).as_posix()
                cnt = len(fp.read_text(encoding="utf-8", errors="replace").splitlines())
                if cnt > 200 and rel not in LEGACY_LINE_EXEMPT:
                    bad.append(f"{rel}={cnt}/200")
    return not bad, bad


def main() -> int:
    py = _find_python()
    rc, out = _run([py, "-m", "pytest", "-q"], BACKEND, env={"PYTHONPATH": ".", "LLM_API_KEY": ""})
    if rc != 0:
        print(f"[FAIL] PYTEST\n{out[-1200:]}")
        return 1
    print("[PASS] PYTEST")

    pnpm = shutil.which("pnpm")
    if pnpm and (FRONTEND / "node_modules").is_dir():
        for tag, script in (("TYPE_CHECK", "type-check"), ("FRONTEND_BUILD", "build")):
            frc, fout = _run([pnpm, script], FRONTEND)
            if frc != 0:
                print(f"[FAIL] {tag}\n{fout[-1200:]}")
                return 1
            print(f"[PASS] {tag}")
        vitest_bin = FRONTEND / "node_modules" / ".bin"
        if (vitest_bin / "vitest").exists() or (vitest_bin / "vitest.cmd").exists():
            trc, tout = _run([pnpm, "test"], FRONTEND)
            if trc != 0:
                print(f"[FAIL] FRONTEND_TEST\n{tout[-1200:]}")
                return 1
            print("[PASS] FRONTEND_TEST")
        else:
            print("[SKIP] FRONTEND_TEST（未安装 vitest，请执行 pnpm install）")
    else:
        print("[SKIP] TYPE_CHECK / FRONTEND_BUILD / FRONTEND_TEST（未检测到 frontend/node_modules，请先 pnpm install）")

    ok, bad = _check_lines()
    if not ok:
        print(f"[FAIL] LINE_LIMIT: {', '.join(bad)}")
        return 1
    print(f"[PASS] LINE_LIMIT（已豁免 {len(LEGACY_LINE_EXEMPT)} 个接入前存量文件）")

    gen_idx = ROOT / "scripts" / "gen_code_index.py"
    if gen_idx.is_file():
        irc, iout = _run([py, str(gen_idx)], ROOT)
        if irc != 0:
            print(f"[FAIL] CODE_INDEX\n{iout}")
            return 1
        print("[PASS] CODE_INDEX")

    print("[ALL PASSED] 全部门禁通过，可进入 pack_review.py 打包或提交。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
