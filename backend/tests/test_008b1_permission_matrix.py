"""008b1 考卷自动化：页面/字段/按钮级 RBAC 权限矩阵建模与演示态裁剪。

覆盖范围（对应 docs/backlog/008b1-rbac-permission-matrix-ui.md 第 4 节，不可篡改）：
- TC-01: types/pde.ts 导出 FieldPermissionSpec / ButtonPermissionSpec，并在
  PdeSchema['meta'] / EntityField / ActionButtonItem 挂载可选 permissions。
- TC-02: PermissionMatrixModal.vue 存在且 <= 200 行；DemoPreviewModal.vue 支持
  预览分组/角色切换并实现 canReadField / canWriteField / canSeeButton 裁剪。
- TC-03: python scripts/verify.py 全绿（由统一门禁执行，不在 pytest 内重复跑）。
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TYPES_TS = ROOT / "frontend" / "src" / "types" / "pde.ts"
MATRIX_VUE = ROOT / "frontend" / "src" / "components" / "PermissionMatrixModal.vue"
DEMO_VUE = ROOT / "frontend" / "src" / "components" / "DemoPreviewModal.vue"
STUDIO_VUE = ROOT / "frontend" / "src" / "views" / "PdeStudioView.vue"


def _read(path: Path) -> str:
    assert path.is_file(), f"缺少文件: {path.relative_to(ROOT)}"
    return path.read_text(encoding="utf-8")


def test_tc01_rbac_type_definitions() -> None:
    """TC-01：RBAC 类型建模挂载到 meta / EntityField / ActionButtonItem。"""
    text = _read(TYPES_TS)
    assert "export interface FieldPermissionSpec" in text, "应导出 FieldPermissionSpec"
    assert "readGroups" in text and "writeGroups" in text, "字段权限应含 readGroups/writeGroups"
    assert "export interface ButtonPermissionSpec" in text, "应导出 ButtonPermissionSpec"
    assert "allowRoles" in text and "allowGroups" in text and "permissionCode" in text
    meta_idx = text.index("interface PdeSchema")
    assert (
        text.index("permissions?: { allowRoles?: string[]; allowGroups?: string[] }", meta_idx) > meta_idx
    ), "PdeSchema['meta'] 应挂载可选 permissions"
    field_idx = text.index("interface EntityField")
    assert text.index("permissions?: FieldPermissionSpec;", field_idx) > field_idx, "EntityField 应挂载 permissions"
    btn_idx = text.index("interface ActionButtonItem")
    assert text.index("permissions?: ButtonPermissionSpec;", btn_idx) > btn_idx, "ActionButtonItem 应挂载 permissions"


def test_tc02_matrix_modal_and_demo_pruning() -> None:
    """TC-02：权限矩阵弹窗存在且行数达标；演示态支持预览分组/角色切换与三维裁剪。"""
    modal = _read(MATRIX_VUE)
    cnt = len(modal.splitlines())
    assert cnt <= 200, f"PermissionMatrixModal.vue 应 <= 200 行，实际 {cnt} 行"
    for kw in (
        "public", "engineering", "product", "finance",
        "admin", "user", "readonly",
        "readGroups", "writeGroups", "allowRoles", "permissionCode",
        "字段权限矩阵", "按钮权限矩阵",
    ):
        assert kw in modal, f"PermissionMatrixModal.vue 应包含: {kw}"

    demo = "\n".join(
        _read(ROOT / "frontend" / "src" / rel)
        for rel in (
            "components/DemoPreviewModal.vue",
            "components/demo/DemoBlockStage.vue",
            "components/demo/DemoMockDrawer.vue",
            "components/demo/DemoSubpageModal.vue",
            "utils/demoPreviewRuntime.ts",
        )
    )
    assert "previewGroup" in demo and "previewRole" in demo, "应提供预览分组/角色切换"
    assert "预览分组" in demo and "预览角色" in demo, "顶部应有分组/角色切换下拉"
    for kw in ("canReadField", "canWriteField", "canSeeButton"):
        assert kw in demo, f"DemoPreviewModal.vue 应实现 {kw} 裁剪"
    assert "!canWriteField(" in demo, "输入框应按 !canWriteField 置只读"
    assert "canSeeButton(" in demo, "按钮应按 canSeeButton 过滤"

    studio = _read(STUDIO_VUE)
    assert "PermissionMatrixModal" in studio, "工作台应挂载 PermissionMatrixModal"
    assert "🔐 权限矩阵" in studio, "顶栏应有权限矩阵入口"
