"""004b 考卷自动化：左侧工作台「表与关系」面板（前端静态契约检查）。

覆盖范围（对应 docs/backlog/004b-studio-left-sql-models-panel.md 第 4 节，不可篡改）：
- TC-01: sqlDdlParser.ts 导出 parseMultiSqlDdl、支持多表与候选关系解析，且文件 <= 120 行。
- TC-02: SqlModelsSidebar.vue 文件 <= 190 行，包含 /models 读写、批量 DDL 导入与 1:N / N:1 / 1:1 关系维护。
- TC-03: PageMenuSidebar.vue 与 PdeStudioView.vue 左侧栏具备「页面树」/「表与关系」切换并挂载 <SqlModelsSidebar>。
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PARSER = ROOT / "frontend" / "src" / "utils" / "sqlDdlParser.ts"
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


def test_tc01_sql_ddl_parser_contract() -> None:
    """TC-01：sqlDdlParser.ts 导出 parseMultiSqlDdl、多表与候选关系解析、<= 120 行。"""
    _line_cnt(PARSER, 120)
    text = _read(PARSER)
    assert "export function parseMultiSqlDdl" in text, "应导出 parseMultiSqlDdl 函数"
    for kw in ("SqlColumnDef", "SqlTableDef", "SqlRelationDef", "suggestedRelations"):
        assert kw in text, f"应对齐 004a 契约类型并输出候选关系: {kw}"
    assert "CREATE" in text, "应按 CREATE TABLE 切分解析多张表"
    assert "REFERENCES" in text, "应支持 REFERENCES 外键解析"
    assert "_id" in text, "应支持 *_id 列名兜底推荐候选关系"
    assert "N:1" in text, "候选关系应为 N:1"


def test_tc02_sql_models_sidebar_contract() -> None:
    """TC-02：SqlModelsSidebar.vue <= 190 行，含 /models 读写、批量 DDL 导入与三类关系维护。"""
    _line_cnt(SIDEBAR, 190)
    text = _read(SIDEBAR)
    assert "/models" in text, "应调用 GET/PUT /api/v1/pde/projects/{id}/models"
    assert "apiRequest" in text, "应通过 apiRequest 读写"
    assert "'PUT'" in text, "应包含 PUT 全量保存"
    assert "parseMultiSqlDdl" in text, "应调用 parseMultiSqlDdl 批量导入"
    assert "导入多表 DDL" in text, "应提供「+ 导入多表 DDL」入口"
    for rel in ("1:N", "N:1", "1:1"):
        assert rel in text, f"应维护 {rel} 关系类型"
    assert "removeRelation" in text, "应支持删除关系"
    for prop in ("token", "projectId", "role"):
        assert prop in text, f"应声明 props: {prop}"


def test_tc03_menu_sidebar_tab_switch_and_mount() -> None:
    """TC-03：左侧栏具备「页面树」/「表与关系」切换并挂载 <SqlModelsSidebar>。"""
    menu_text = _read(MENU)
    studio_text = _read(STUDIO)
    assert "sideTab" in menu_text, "PageMenuSidebar 应包含 sideTab 切换状态"
    assert "'pages'" in menu_text and "'models'" in menu_text, "sideTab 应支持 pages/models 两个取值"
    assert "页面树" in menu_text and "表与关系" in menu_text, "应渲染两个 Tab 文案"
    assert "<SqlModelsSidebar" in menu_text, "models Tab 应挂载 <SqlModelsSidebar>"
    assert ':token="token"' in studio_text, "PdeStudioView 应向 PageMenuSidebar 传 token"
    assert ':project-id="currentProjectId"' in studio_text, "PdeStudioView 应传 project-id"
    assert ':role="role"' in studio_text, "PdeStudioView 应传 role"
