---
ticket: "004c"
depends_on:
  - "004b"
allowed_files:
  - frontend/src/utils/relationFormGenerator.ts
  - frontend/src/components/SqlModelsSidebar.vue
  - frontend/src/components/PageMenuSidebar.vue
  - frontend/src/views/PdeStudioView.vue
  - backend/tests/test_004c_relation_form_gen.py
max_files: 5
---
# 004c-generate-form-from-relations

- **状态**：Approved
- **提出日期**：2026-12-07
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `004c-generate-form-from-relations`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/004c-generate-form-from-relations.md`、`frontend/src/utils/sqlDdlParser.ts`、`frontend/src/components/SqlModelsSidebar.vue`、`frontend/src/components/PageMenuSidebar.vue`、`frontend/src/views/PdeStudioView.vue`，并从 `main` 切出 `feat/004c-generate-form-from-relations`。
2. 【第 2 轮并发改码 + 写考卷】新增 `frontend/src/utils/relationFormGenerator.ts`（<= 160 行）与 `backend/tests/test_004c_relation_form_gen.py`，按契约修改 `SqlModelsSidebar.vue`、`PageMenuSidebar.vue`、`PdeStudioView.vue`。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
打通「表结构 + 关系 → 直接生成表单」最后一公里：在左侧工作台选中主表后，一键根据已维护的 `N:1` 外键参照与 `1:N` 主从子表关系生成完整 `PdeSchema` 页面并打开编辑。

## 2. 精确契约与修改指南（新文件 `<= 200` 行）

### 2.1 新增 `frontend/src/utils/relationFormGenerator.ts`（`<= 160` 行）
- 导出函数：
  ```ts
  export function buildSchemaFromTableRelations(
    mainTable: SqlTableDef,
    allTables: SqlTableDef[],
    relations: SqlRelationDef[],
    projectCode: string,
  ): PdeSchema
  ```
- 生成规则：
  - 主页面 `pageKind: 'form'`，`pageName: "${mainTable.table_title || mainTable.table_name}表单"`；
  - 将 `mainTable.columns` 转为 `EntityField[]`；若某列命中 `N:1` 关系（`r.source_table === mainTable.table_name && r.source_field === col.key`），自动设为 `uiComponent: 'select'`、`sourceType: 'external_api'`，并填充 `apiSource: { method: 'GET', endpoint: '/api/' + r.target_table, valuePath: r.display_field || 'name', trigger: 'on_load', dependsOn: [] }`；
  - 主表单区块 `FormSection`（绑定全部非主键字段，2 列排版）；
  - 对每个关联的 `1:N` 子表（`r.source_table === mainTable.table_name && r.relation_type === '1:N'`），在主表单下方追加一个 `DataTable` 明细子表区块（标题为 `子表: ${subTitle}`，`columns` 取子表前 6 个非外键列，并将子表字段一并合并进 `entities`）。

### 2.2 接线 `SqlModelsSidebar.vue` → `PageMenuSidebar.vue` → `PdeStudioView.vue`
- `SqlModelsSidebar.vue`：每张表旁增加「⚡ 生成表单」按钮，点击后调用 `buildSchemaFromTableRelations` 并 emit `('generated-page', schema)`。
- `PageMenuSidebar.vue`：透传 `@generated-page="$emit('generated-page', $event)"`。
- `PdeStudioView.vue`：接收 `@generated-page="handleGeneratedRelationPage"`，将新页面推入 `pages`、切换 `activePageId` 并立即调用 `saveCurrentPage()` 持久化。

## 3. 允许修改文件与红线
- **允许新增**：`frontend/src/utils/relationFormGenerator.ts`、`backend/tests/test_004c_relation_form_gen.py`
- **允许修改**：`frontend/src/components/SqlModelsSidebar.vue`、`frontend/src/components/PageMenuSidebar.vue`、`frontend/src/views/PdeStudioView.vue`
- **严禁触碰**：`backend/src/`、历史测试、`frontend/src/App.vue`；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_004c_relation_form_gen.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 检查 `relationFormGenerator.ts` | 导出 `buildSchemaFromTableRelations`，处理 `N:1`（`external_api`）与 `1:N` 子表区块，文件 `<= 160` 行 |
| TC-02 | 检查 `SqlModelsSidebar.vue` 与 `PageMenuSidebar.vue` | 含「⚡ 生成表单」按钮及 `generated-page` 事件透传 |
| TC-03 | 检查 `PdeStudioView.vue` | 接收 `@generated-page` 并落库选中新生成表单页 |
