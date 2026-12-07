"""005c 考卷：004 多表关系向后端代码生成穿透契约测试（TC-01 ~ TC-02；TC-03 由 scripts/verify.py 门禁直接覆盖）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "frontend" / "src"


def _read(rel: str) -> str:
    return (FE / rel).read_text(encoding="utf-8")


# ---------- TC-01: backendRelationExporter 存在、行数与导出符号 ----------

def test_tc01_relation_exporter_exists_and_exports():
    path = FE / "utils" / "backendRelationExporter.ts"
    assert path.is_file()
    src = path.read_text(encoding="utf-8")
    assert len(src.splitlines()) <= 200  # 考卷行数上限
    assert "export interface ProjectSqlModels" in src
    assert "export function collectTableRelations" in src
    assert "export function buildRelationDdlSql" in src
    assert "export function buildRelationSchemaFields" in src
    assert "export function buildRelationRepoMethods" in src
    # 复用 004a sqlDdlParser 的表/关系类型契约
    assert "from './sqlDdlParser'" in src
    assert "SqlTableDef" in src and "SqlRelationDef" in src


def test_tc01_collect_relations_contract():
    src = _read("utils/backendRelationExporter.ts")
    # 可选参数兜底：无 sqlModels 时 oneToMany / manyToOne 均返回空数组
    assert "sqlModels?: ProjectSqlModels" in src
    assert "oneToMany: SqlRelationDef[]" in src
    assert "manyToOne: SqlRelationDef[]" in src
    # 兼容 1:N / N:1 两种录入方向（N:1 的 source 为持外键子表；1:N 的 source 为父表）
    assert "r.relation_type === 'N:1'" in src
    assert "r.relation_type === '1:N'" in src


# ---------- TC-02: 1:N 事务 / N:1 联查模板与导出接线 ----------

def test_tc02_relation_repo_method_templates():
    src = _read("utils/backendRelationExporter.ts")
    # N:1 LEFT JOIN 联查并选取 display_field 展示字段
    assert "list_items_with_refs" in src
    assert "LEFT JOIN" in src
    assert "display_field" in src
    # 1:N 详情挂载 + 同事务写入（主表落库后循环插入子表）
    assert "get_detail_with_children" in src
    assert "create_with_children" in src
    assert "async with conn.transaction():" in src
    # DDL 外键索引与 Pydantic 子表列表字段
    assert "CREATE INDEX IF NOT EXISTS idx_" in src
    assert ": list[dict[str, Any]] | None = None" in src


def test_tc02_backend_exporter_wires_sql_models():
    src = _read("utils/backendExporter.ts")
    # 生成入口带可选末尾参数 sqlModels 且向后兼容
    assert "sqlModels?: ProjectSqlModels" in src
    assert "generateBackendProjectBundle(pages: PdeSchema[], sqlModels?: ProjectSqlModels)" in src
    # 关系产物按 .sql / _schema.py / _repo.py 拼接，缺省时输出与原版 100% 兼容
    assert "buildRelationDdlSql(tableName, sqlModels)" in src
    assert "buildRelationSchemaFields(tableName, sqlModels)" in src
    assert "buildRelationRepoMethods(tableName, sqlModels)" in src


def test_tc02_frontend_exporter_and_modal_pass_through():
    fe = _read("utils/frontendExporter.ts")
    # 两个生成入口均增加可选末尾参数并透传给后端包生成器
    assert "sqlModels?: ProjectSqlModels" in fe
    assert "generateBackendProjectBundle(pages, sqlModels)" in fe
    modal = _read("components/CodegenPreviewModal.vue")
    # 弹窗拉取项目关系模型（失败静默回退）并传入导出方法
    assert "projectId?: string" in modal
    assert "/api/v1/pde/projects/" in modal
    assert "/models" in modal
    assert "generateBackendPageFiles(props.currentPage, props.allPages, sqlModels.value)" in modal
