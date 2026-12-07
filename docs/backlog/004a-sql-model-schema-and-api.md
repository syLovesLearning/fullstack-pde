---
ticket: "004a"
depends_on: []
allowed_files:
  - backend/scripts/init_db.sql
  - backend/src/schemas/pde_model.py
  - backend/src/repositories/pde_model_repo.py
  - backend/src/api/pde_model.py
  - backend/src/api/__init__.py
  - backend/tests/test_004a_sql_models.py
max_files: 6
---
# 004a-sql-model-schema-and-api

- **状态**：InReview
- **提出日期**：2026-12-07
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `004a-sql-model-schema-and-api`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/004a-sql-model-schema-and-api.md`、`backend/scripts/init_db.sql`、`backend/src/api/__init__.py`、`backend/src/api/deps.py`，并从 `main` 切出 `feat/004a-sql-model-schema-and-api`。
2. 【第 2 轮并发改码 + 写考卷】严格按第 2~3 节契约修改 `init_db.sql`、`api/__init__.py`，新增 `schemas/pde_model.py`、`repositories/pde_model_repo.py`、`api/pde_model.py` 与 `backend/tests/test_004a_sql_models.py`（每个新 `.py` 文件严格 `<= 200` 行）。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
为「SQL 多表结构与表关系维护」提供项目级 PostgreSQL 持久化与 REST 接口，支持在一个项目内保存数十张 SQL 表结构及 `1:N` / `N:1` / `1:1` 关联关系。

## 2. 精确契约与修改指南（新文件 `<= 200` 行）

### 2.1 修改 `backend/scripts/init_db.sql`
- 追加建表语句：
  ```sql
  CREATE TABLE IF NOT EXISTS pde_sql_models (
      project_id     UUID PRIMARY KEY REFERENCES pde_projects(id) ON DELETE CASCADE,
      tables_json    JSONB NOT NULL DEFAULT '[]'::jsonb,
      relations_json JSONB NOT NULL DEFAULT '[]'::jsonb,
      updated_by     UUID REFERENCES users(id) ON DELETE SET NULL,
      updated_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
  );
  ```

### 2.2 新增 `backend/src/schemas/pde_model.py`（`<= 70` 行）
- `SqlColumnDef(BaseModel)`: `key: str`, `label: str`, `sql_type: str = "VARCHAR(64)"`, `field_type: str = "string"`, `ui_component: str = "input"`, `required: bool = False`, `is_pk: bool = False`
- `SqlTableDef(BaseModel)`: `table_name: str`, `table_title: str = ""`, `columns: list[SqlColumnDef] = Field(default_factory=list)`
- `SqlRelationDef(BaseModel)`: `id: str`, `source_table: str`, `target_table: str`, `relation_type: Literal["1:N", "N:1", "1:1"]`, `source_field: str`, `target_field: str = "id"`, `display_field: str = ""`
- `ProjectSqlModelsUpsert(BaseModel)`: `tables: list[SqlTableDef] = Field(default_factory=list)`, `relations: list[SqlRelationDef] = Field(default_factory=list)`

### 2.3 新增 `backend/src/repositories/pde_model_repo.py`（`<= 90` 行）
- `PdeModelRepo(pool: AsyncConnectionPool)`：
  - `get_models(project_id: UUID) -> dict[str, Any]`（无记录时返回 `{"project_id": str(project_id), "tables": [], "relations": []}`）
  - `upsert_models(project_id: UUID, tables: list[dict[str, Any]], relations: list[dict[str, Any]], user_id: UUID) -> dict[str, Any]`

### 2.4 新增 `backend/src/api/pde_model.py`（`<= 70` 行）并挂载至 `backend/src/api/__init__.py`
- 路由前缀 `/api/v1/pde/projects/{project_id}/models`：
  - `GET ""`：需 `get_current_auth`，返回项目表库与关系；
  - `PUT ""`：需 `require_writable`，保存项目全部表与关系并返回最新对象。
- 通过局部依赖 `get_pde_model_repo(request: Request)` 构造（**禁止修改 `deps.py`**）。

## 3. 允许修改文件与红线
- **允许新增**：`backend/src/schemas/pde_model.py`、`backend/src/repositories/pde_model_repo.py`、`backend/src/api/pde_model.py`、`backend/tests/test_004a_sql_models.py`
- **允许修改**：`backend/scripts/init_db.sql`、`backend/src/api/__init__.py`
- **严禁触碰**：`backend/src/api/deps.py`、`backend/src/api/pde.py`、`frontend/`、历史测试；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_004a_sql_models.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 未携带 Token 请求 `GET /api/v1/pde/projects/{project_id}/models` | 返回 `401` |
| TC-02 | `readonly` 角色请求 `PUT .../models` | 返回 `403`（`require_writable` 拦截） |
| TC-03 | `admin` 角色先 `GET` 空模型 → `PUT` 写入 2 张表 + 1 条 `1:N` 关系 → 再 `GET` 读回 | 依次返回空列表、`200`（含 `tables` 2 项与 `relations` 1 项）与一致读回结果 |
