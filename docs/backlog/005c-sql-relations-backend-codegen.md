---
depends_on: [fix-003]
allowed_files:
- frontend/src/utils/backendRelationExporter.ts
- frontend/src/utils/backendExporter.ts
- frontend/src/utils/frontendExporter.ts
- frontend/src/components/CodegenPreviewModal.vue
- backend/tests/test_005c_relation_codegen.py
max_files: 5
---

# 005c：004 多表关系向后端代码生成穿透（1:N 事务与 N:1 联查）

- **状态**：Approved  
- **分支**：`feat/005c-sql-relations-backend-codegen`  
- **优先级**：P1

## 1. 背景与目标

`004a~004c` 已实现项目级 SQL 多表结构与 1:N / N:1 关系持久化及前端表单生成，但 `backendExporter.ts` 仍按单表 CRUD 生成。本单新建独立模块 `backendRelationExporter.ts`（`<= 200` 行），将 1:N 主子表事务写入/级联查询与 N:1 `LEFT JOIN` 展示字段穿透到导出的 FastAPI 后端代码中。

## 2. 精确改造契约

1. **新建 `frontend/src/utils/backendRelationExporter.ts`**（`<= 200` 行）：  
   - 导出类型：`export interface ProjectSqlModels { tables: SqlTableDef[]; relations: SqlRelationDef[] }`（复用 `./sqlDdlParser` 类型）；  
   - 导出纯函数：  
     - `collectTableRelations(tableName: string, sqlModels?: ProjectSqlModels)`: 返回 `{ oneToMany: SqlRelationDef[]; manyToOne: SqlRelationDef[] }`（无 `sqlModels` 时返回空数组）；  
     - `buildRelationDdlSql(tableName: string, sqlModels?: ProjectSqlModels): string`: 针对 `oneToMany` 子表生成外键索引注释与 `CREATE INDEX IF NOT EXISTS idx_<target>_<target_field> ON <target> (<target_field>);`；  
     - `buildRelationSchemaFields(tableName: string, sqlModels?: ProjectSqlModels): string`: 针对每个 `oneToMany` 关系生成 Pydantic 字段 `items_<target_table>: list[dict[str, Any]] | None = None`；  
     - `buildRelationRepoMethods(tableName: string, sqlModels?: ProjectSqlModels): string`:  
       - 存在 `manyToOne` 时，生成 `list_items_with_refs` 方法（使用 `LEFT JOIN <target_table> ON <tableName>.<source_field> = <target_table>.<target_field>` 并选取 `display_field`）；  
       - 存在 `oneToMany` 时，生成 `get_detail_with_children(self, item_id: int)` 与 `create_with_children(self, data: dict[str, Any])` 方法，后者显式使用 `async with conn.transaction():` 在同一事务内写入主表并循环插入子表记录。  
2. **修改 `frontend/src/utils/backendExporter.ts`**（薄接入）：  
   - `generateBackendPageFiles(page, relatedPages?, sqlModels?)` 与 `generateBackendProjectBundle(pages, sqlModels?)` 增加可选参数 `sqlModels?: ProjectSqlModels`；  
   - 无 `sqlModels` 或当前表无关联关系时，输出与原版 100% 兼容；  
   - 有关系时，将 `buildRelationDdlSql`、`buildRelationSchemaFields`、`buildRelationRepoMethods` 拼接至对应 `.sql`、`_schema.py`、`_repo.py`。  
3. **修改 `frontend/src/utils/frontendExporter.ts` & `CodegenPreviewModal.vue`**：  
   - `generateProjectScaffoldBundle` 与 `generateSafeIncrementalBundle` 增加可选末尾参数 `sqlModels?: ProjectSqlModels` 透传给 `generateBackendProjectBundle`；  
   - `CodegenPreviewModal.vue` 增加可选 prop `projectId?: string`（或在 `onMounted` 从 `props.currentPage.meta.projectId` / `apiRequest` 拉取 `/api/v1/pde/projects/${projectId}/models`，失败静默回退空模型），将 `sqlModels` 传入导出方法。  
4. **新建 `backend/tests/test_005c_relation_codegen.py`**（`<= 100` 行）：校验 `backendRelationExporter.ts` 行数限制及 1:N / N:1 模板关键字契约。

## 3. 严禁触碰的红线

- 严禁修改 `backend/src/api/pde_model.py`、`backend/src/repositories/pde_model_repo.py`、`frontend/src/utils/sqlDdlParser.ts`。  
- 严禁在生成的后端代码中引入任何 ORM 框架。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/src/utils/backendRelationExporter.ts` 存在且 `<= 200` 行，导出 `collectTableRelations`、`buildRelationDdlSql`、`buildRelationSchemaFields`、`buildRelationRepoMethods`。  
- `TC-02`：`backendRelationExporter.ts` 包含 `async with conn.transaction():` 与 `LEFT JOIN` 模板生成逻辑；`backendExporter.ts` 已接入 `sqlModels` 可选参数且向后兼容。  
- `TC-03`：`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `005c`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/005c-sql-relations-backend-codegen.md`、`frontend/src/utils/sqlDdlParser.ts`、`frontend/src/components/CodegenPreviewModal.vue`，切出分支 `feat/005c-sql-relations-backend-codegen`。  
2. 并发新建 `frontend/src/utils/backendRelationExporter.ts`（`<= 200` 行），对 `backendExporter.ts`、`frontendExporter.ts`、`CodegenPreviewModal.vue` 做薄接入，并新建 `backend/tests/test_005c_relation_codegen.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。