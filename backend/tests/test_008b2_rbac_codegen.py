"""008b2 考卷自动化：RBAC 权限矩阵双端代码生成（Vue3 权限守卫 + FastAPI 路由/字段裁剪）。

覆盖范围（对应 docs/backlog/008b2-rbac-dual-codegen-export.md 第 4 节，不可篡改）：
- TC-01: permissionExporter.ts 存在且 <= 200 行，导出 generateFrontendPermissionRuntime /
  buildButtonPermissionAttr / buildBackendPermissionHelperPy。
- TC-02: frontendExporter.ts 输出 src/pde-runtime/permission.ts 并接入 canUseButton/canReadField；
  backendExporter.ts 在存在字段权限时注入 _filter_sensitive_fields 响应裁剪。
- TC-03: python scripts/verify.py 全绿（由统一门禁执行，不在 pytest 内重复跑）。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PERM_TS = ROOT / "frontend" / "src" / "utils" / "permissionExporter.ts"
FE_EXP_TS = ROOT / "frontend" / "src" / "utils" / "frontendExporter.ts"
BE_EXP_TS = ROOT / "frontend" / "src" / "utils" / "backendExporter.ts"


def _read(path: Path) -> str:
    assert path.is_file(), f"缺少文件: {path.relative_to(ROOT)}"
    return path.read_text(encoding="utf-8")


# ---------- TC-01: permissionExporter 模块存在、行数与导出符号 ----------

def test_tc01_permission_exporter_exists_and_exports():
    src = _read(PERM_TS)
    assert len(src.splitlines()) <= 200, "permissionExporter.ts 应 <= 200 行"
    for sym in (
        "export function generateFrontendPermissionRuntime(): string",
        "export function buildButtonPermissionAttr(btn: ActionButtonItem): string",
        "export function buildBackendPermissionHelperPy(page: PdeSchema): string",
    ):
        assert sym in src, f"permissionExporter.ts 应导出: {sym}"


def test_tc01_runtime_and_backend_helper_contract():
    src = _read(PERM_TS)
    # 前端运行时：读取 localStorage user_info 的 role/groups，导出三维判定（admin 全放行 / 未配置默认放行）
    assert "localStorage.getItem('user_info')" in src
    for kw in ("canReadField(fieldPerm", "canWriteField(fieldPerm", "canUseButton(btnPerm"):
        assert kw in src, f"权限运行时应导出: {kw}"
    # 后端片段：敏感字段清单、响应裁剪与页面门禁（X-User-Role / X-User-Groups 请求头 + 403）
    for kw in (
        "FIELD_READ_GROUPS: dict[str, list[str]]",
        "_filter_sensitive_fields(row: dict[str, Any], role: str, groups: list[str])",
        "_require_page_access(request: Request)",
        'request.headers.get("X-User-Role")',
        'request.headers.get("X-User-Groups")',
        "status_code=403",
    ):
        assert kw in src, f"后端权限片段应包含: {kw}"


# ---------- TC-02: 双端导出器接线 ----------

def test_tc02_frontend_exporter_wires_permission_runtime():
    src = _read(FE_EXP_TS)
    assert "'src/pde-runtime/permission.ts': generateFrontendPermissionRuntime()" in src
    # usePdePage 模板：isVisible 接入 canReadField，isReadonly 接入 !canWriteField
    assert "canReadField(f?.permissions)" in src
    assert "!canWriteField(f.permissions)" in src
    # 按钮/表格列：按需拼接权限 v-if，并按需引入权限守卫（兼容无权限页面）
    assert "buildButtonPermissionAttr(btn" in src or "buildButtonPermissionAttr(b)" in src
    assert 'v-if="canReadField(' in src
    assert "import { canReadField, canUseButton } from '@/pde-runtime/permission';" in src


def test_tc02_backend_exporter_injects_sensitive_pruning():
    src = _read(BE_EXP_TS)
    # 仅当页面或字段存在 permissions 配置时注入权限守卫（无权限时与原版输出 100% 兼容）
    assert "hasPagePerm || hasFieldPerm" in src
    assert "buildBackendPermissionHelperPy(page)" in src
    # list / detail 返回前调用 _filter_sensitive_fields 裁剪敏感字段
    assert "_filter_sensitive_fields(r, _header_role(request), _header_groups(request))" in src
    assert "_filter_sensitive_fields(row, _header_role(request), _header_groups(request))" in src
