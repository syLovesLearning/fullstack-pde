---
ticket: "004b"
depends_on:
  - "004a"
allowed_files:
  - frontend/src/utils/sqlDdlParser.ts
  - frontend/src/components/SqlModelsSidebar.vue
  - frontend/src/components/PageMenuSidebar.vue
  - frontend/src/views/PdeStudioView.vue
  - backend/tests/test_004b_left_sql_models.py
max_files: 5
---
# 004b-studio-left-sql-models-panel

- **状态**：InReview
- **提出日期**：2026-12-07
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `004b-studio-left-sql-models-panel`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/004b-studio-left-sql-models-panel.md`、`frontend/src/components/PageMenuSidebar.vue`、`frontend/src/views/PdeStudioView.vue`，并从 `main` 切出 `feat/004b-studio-left-sql-models-panel`。
2. 【第 2 轮并发改码 + 写考卷】新增 `frontend/src/utils/sqlDdlParser.ts`（<= 120 行）、`frontend/src/components/SqlModelsSidebar.vue`（<= 190 行）与 `backend/tests/test_004b_left_sql_models.py`，按契约修改 `PageMenuSidebar.vue` 与 `PdeStudioView.vue`。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
按用户确认的方案，将**「SQL 表结构与表关系维护」直接放进左侧工作台**：在左侧栏支持切换「页面树 ｜ 表与关系」，可批量导入多张 `CREATE TABLE` DDL 并维护 `1:N` / `N:1` / `1:1` 关联关系。

## 2. 精确契约与修改指南（新文件 `<= 200` 行）

### 2.1 新增 `frontend/src/utils/sqlDdlParser.ts`（`<= 120` 行）
- 导出类型与函数：
  - `SqlColumnDef`, `SqlTableDef`, `SqlRelationDef`（与 `004a` 后端模型字段对齐：`table_name`, `table_title`, `columns`, `source_table`, `target_table`, `relation_type`, `source_field`, `target_field`, `display_field`）
  - `parseMultiSqlDdl(sqlText: string): { tables: SqlTableDef[]; suggestedRelations: SqlRelationDef[] }`：支持按 `CREATE TABLE` 切分解析多张表，并依据 `REFERENCES` 或 `*_id` 列名自动推荐候选 `N:1` 关系。

### 2.2 新增 `frontend/src/components/SqlModelsSidebar.vue`（`<= 190` 行）
- Props：`{ token: string; projectId: string; role: string }`
- 能力：
  - 加载/保存项目表库与关系（调用 `GET / PUT /api/v1/pde/projects/${projectId}/models`，通过 `apiRequest`）；
  - 展示已导入表列表（表名、中文标题、字段数，支持展开查看列）与关系列表；
  - 提供「+ 导入多表 DDL」弹窗（粘贴多段 `CREATE TABLE`，调用 `parseMultiSqlDdl` 合并入当前表库并自动保存）；
  - 提供「+ 添加表关系」表单（选择 `source_table`、`relation_type` (`1:N` | `N:1` | `1:1`)、`target_table`、`source_field`、`target_field`、`display_field`）与删除关系按钮。

### 2.3 修改 `frontend/src/components/PageMenuSidebar.vue` & `PdeStudioView.vue`
- `PageMenuSidebar.vue`：新增 props `token?: string`、`projectId?: string`、`role?: string`；在 `.side-header` 顶部增加 Tab 切换 `sideTab: 'pages' | 'models'`（「页面树」｜「表与关系」），切换到 `'models'` 时渲染 `<SqlModelsSidebar>`。
- `PdeStudioView.vue`：向 `<PageMenuSidebar>` 传递 `:token="token" :project-id="currentProjectId" :role="role"`。

## 3. 允许修改文件与红线
- **允许新增**：`frontend/src/utils/sqlDdlParser.ts`、`frontend/src/components/SqlModelsSidebar.vue`、`backend/tests/test_004b_left_sql_models.py`
- **允许修改**：`frontend/src/components/PageMenuSidebar.vue`、`frontend/src/views/PdeStudioView.vue`
- **严禁触碰**：`backend/src/`、历史测试、`frontend/src/App.vue`、`SqlFieldImportView.vue`；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_004b_left_sql_models.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 检查 `sqlDdlParser.ts` | 导出 `parseMultiSqlDdl`、支持多表与候选关系解析，且文件 `<= 120` 行 |
| TC-02 | 检查 `SqlModelsSidebar.vue` | 文件 `<= 190` 行，包含 `/models` 读写、批量 DDL 导入与 `1:N` / `N:1` / `1:1` 关系维护 |
| TC-03 | 检查 `PageMenuSidebar.vue` 与 `PdeStudioView.vue` | 左侧栏具备「页面树」/「表与关系」切换并挂载 `<SqlModelsSidebar>` |
