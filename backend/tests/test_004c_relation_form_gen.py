"""004c 考卷自动化：表结构 + 关系一键生成表单页（前端静态契约检查）。

覆盖范围（对应 docs/backlog/004c-generate-form-from-relations.md 第 4 节，不可篡改）：
- TC-01: relationFormGenerator.ts 导出 buildSchemaFromTableRelations，处理 N:1（external_api）与 1:N 子表区块，文件 <= 160 行。
- TC-02: SqlModelsSidebar.vue 与 PageMenuSidebar.vue 含「⚡ 生成表单」按钮及 generated-page 事件透传。
- TC-03: PdeStudioView.vue 接收 @generated-page 并落库选中新生成表单页。
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GENERATOR = ROOT / "frontend" / "src" / "utils" / "relationFormGenerator.ts"
SIDEBAR = ROOT / "frontend" / "src" / "components" / "SqlModelsSidebar.vue"
MENU = ROOT / "frontend" / "src" / "components" / "PageMenuSidebar.vue"
STUDIO = ROOT / "frontend" / "src" / "views" / "PdeStudioView.vue"


def _read(path: Path) -> str:
    assert path.is_file(), f"缺少文件: {path.relative_to(ROOT)}"
    return path.read_text(encoding="utf-8")


def _line_cnt(path: Path, limit: int) -> int:
    cnt = len(path.read_text(encoding="utf-8").splitlines())
    assert cnt <= limit, f"{path.name} 应 <= {limit} 行，实际 {cnt} 行"
    return cnt


def test_tc01_relation_form_generator_contract() -> None:
    """TC-01：导出 buildSchemaFromTableRelations，N:1（external_api）与 1:N 子表区块，<= 160 行。"""
    _line_cnt(GENERATOR, 160)
    text = _read(GENERATOR)
    assert "export function buildSchemaFromTableRelations" in text, "应导出 buildSchemaFromTableRelations"
    for kw in ("SqlTableDef", "SqlRelationDef", "PdeSchema"):
        assert kw in text, f"应对齐 004a 契约类型并返回页面契约: {kw}"
    assert "'N:1'" in text, "应按 N:1 关系识别外键参照列"
    assert "'select'" in text, "外键列应自动设为 select 下拉"
    assert "external_api" in text, "外键列应设 sourceType: external_api"
    assert "apiSource" in text, "外键列应填充 apiSource 远端选项来源"
    assert "'1:N'" in text, "应按 1:N 关系识别主从子表"
    assert "FormSection" in text, "主表应生成 FormSection 表单区块"
    assert "DataTable" in text, "子表应追加 DataTable 明细区块"
    assert "子表: " in text, "子表区块标题应为「子表: xxx」"


def test_tc02_generate_button_and_event_passthrough() -> None:
    """TC-02：SqlModelsSidebar 含「⚡ 生成表单」按钮，PageMenuSidebar 透传 generated-page。"""
    sidebar_text = _read(SIDEBAR)
    menu_text = _read(MENU)
    assert "⚡ 生成表单" in sidebar_text, "SqlModelsSidebar 每张表旁应有「⚡ 生成表单」按钮"
    assert "buildSchemaFromTableRelations" in sidebar_text, "点击按钮应调用 buildSchemaFromTableRelations"
    assert "generated-page" in sidebar_text, "应向父组件 emit generated-page 事件"
    assert "@generated-page" in menu_text, "PageMenuSidebar 应监听 SqlModelsSidebar 的 generated-page"
    assert "$emit('generated-page', $event)" in menu_text, "应将 generated-page 事件向上透传"


def test_tc03_studio_receives_and_persists() -> None:
    """TC-03：PdeStudioView 接收 @generated-page 并落库选中新生成表单页。"""
    text = _read(STUDIO)
    assert '@generated-page="handleGeneratedRelationPage"' in text, "应接收 generated-page 事件"
    assert "handleGeneratedRelationPage" in text, "应实现 handleGeneratedRelationPage 处理函数"
    assert "pages.push" in text, "应将新页面推入 pages"
    assert "selectPage" in text, "应切换 activePageId 选中新生成页面"
    assert "saveCurrentPage" in text, "应立即调用 saveCurrentPage 持久化"
