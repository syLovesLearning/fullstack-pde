"""009b2 考卷自动化：前端 Vitest 接入与 verify.py FRONTEND_TEST 门禁（静态契约检查）。

覆盖范围（对应 docs/backlog/009b2-frontend-vitest-and-verify-gate.md 第 4 节，不可篡改）：
- TC-01: package.json 含 "test": "vitest run"，core_engines.spec.ts 存在并覆盖 5 大核心引擎。
- TC-02: verify.py 集成 FRONTEND_TEST 检查与未安装 vitest 的优雅降级分支。
- TC-03: python scripts/verify.py 全绿由顶层门禁执行承担，pytest 内校验门禁顺序与既有 5 项门禁保留。
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "frontend" / "package.json"
SPEC = ROOT / "frontend" / "tests" / "core_engines.spec.ts"
VERIFY = ROOT / "scripts" / "verify.py"


def _read(path: Path) -> str:
    assert path.is_file(), f"缺少文件: {path.relative_to(ROOT)}"
    return path.read_text(encoding="utf-8")


def test_tc01_vitest_script_and_spec_coverage() -> None:
    """TC-01：vitest 脚本与考卷就位，覆盖 5 大核心引擎且 <= 195 行。"""
    pkg = json.loads(PKG.read_text(encoding="utf-8"))
    assert pkg["scripts"]["test"] == "vitest run", "package.json 应新增 test: vitest run"
    assert "vitest" in pkg.get("devDependencies", {}), "devDependencies 应包含 vitest"
    cnt = len(SPEC.read_text(encoding="utf-8").splitlines())
    assert cnt <= 195, f"core_engines.spec.ts 应 <= 195 行，实际 {cnt} 行"
    text = _read(SPEC)
    for mod in ("pdeOpsApplier", "schemaVersionDiff", "sqlDdlParser", "relationFormGenerator", "frontendExporter", "backendExporter"):
        assert mod in text, f"考卷应覆盖核心引擎: {mod}"


def test_tc02_verify_gate_and_graceful_skip() -> None:
    """TC-02：FRONTEND_TEST 门禁、pnpm test 执行与 [SKIP] 降级分支。"""
    text = _read(VERIFY)
    assert "[PASS] FRONTEND_TEST" in text and "[FAIL] FRONTEND_TEST" in text, "应输出 FRONTEND_TEST PASS/FAIL"
    assert "[SKIP] FRONTEND_TEST" in text, "未安装 vitest 时应优雅降级为 SKIP"
    assert '[pnpm, "test"]' in text, "应通过 pnpm test 运行 vitest 套件"
    assert '"vitest.cmd"' in text, "应兼容 Windows vitest.cmd 探测"
    assert '"node_modules" / ".bin"' in text, "应探测 frontend/node_modules/.bin/vitest"


def test_tc03_gate_order_and_legacy_gates() -> None:
    """TC-03：FRONTEND_TEST 接在 FRONTEND_BUILD 后，既有 5 项门禁完整保留。"""
    text = _read(VERIFY)
    for gate in ("PYTEST", "TYPE_CHECK", "FRONTEND_BUILD", "LINE_LIMIT", "CODE_INDEX"):
        assert gate in text, f"既有门禁不可破坏: {gate}"
    assert text.index("FRONTEND_BUILD") < text.index("[PASS] FRONTEND_TEST"), "FRONTEND_TEST 应在 FRONTEND_BUILD 通过后执行"
    assert "LEGACY_LINE_EXEMPT" in text, "存量行数豁免应保留"
