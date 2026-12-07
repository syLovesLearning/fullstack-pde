---
depends_on: [005b1]
allowed_files:
- frontend/src/types/pde.ts
- frontend/src/data/blockTemplates.ts
- frontend/src/components/EditableSubTable.vue
- frontend/src/components/AdminCanvas.vue
- frontend/src/components/DemoPreviewModal.vue
- backend/tests/test_006a1_editable_subtable.py
max_files: 6
---

# 006a1：主子表行内编辑区块（EditableSubTable）定义与画布/演示态编辑

- **状态**：Approved  
- **分支**：`feat/006a1-editable-subtable-schema-and-ui`  
- **优先级**：P1

## 1. 背景与目标

表单页常需要录入一对多明细（如报价单明细行、采购物料行、IQC 检验项目行），目前 `FormSection` 与 `DataTable` 彼此分离，缺乏行内增删改能力。本单新增区块类型 `EditableSubTable` 及独立组件 `EditableSubTable.vue`，打通画布静态预览与演示态行内编辑、提交附带明细数组。

## 2. 精确改造契约

1. **`frontend/src/types/pde.ts`**：  
   - 在 `BlockType` 联合类型中新增 `'EditableSubTable'`。  
   - 约定其 `props` 结构：`{ subFieldKey: string; subEntityId?: string; columns: string[]; allowAdd?: boolean; allowDelete?: boolean }`（默认 `subFieldKey: 'items'`）。  
2. **`frontend/src/data/blockTemplates.ts`**：  
   - 在 `BLOCK_TEMPLATES` 与 `createBlockFromTemplate` 中补充 `EditableSubTable` 模板（默认 `w: 12, h: 6`，`props: { subFieldKey: 'items', columns: [], allowAdd: true, allowDelete: true }`）。  
3. **新建 `frontend/src/components/EditableSubTable.vue`**（`<= 200` 行）：  
   - `props`: `{ title?: string; columns: string[]; fields: EntityField[]; modelValue: Record<string, any>[]; readonly?: boolean; allowAdd?: boolean; allowDelete?: boolean; projectDicts?: ProjectDictItem[] }`  
   - `emits`: `(e: 'update:modelValue', rows: Record<string, any>[]): void` 与 `(e: 'cell-change', payload: { rowIndex: number; fieldKey: string; value: any }): void`  
   - 行为：支持 `input` / `number` / `select`（支持绑定 `dictCode` 读取 `projectDicts`）/ `date` 行内控件渲染；非 `readonly` 且 `allowAdd !== false` 时顶部展示「+ 新增明细行」按钮，行尾提供「删除」按钮；`readonly === true` 时禁用所有输入框并隐藏增删按钮。  
4. **`frontend/src/components/AdminCanvas.vue` & `DemoPreviewModal.vue`**（薄接入）：  
   - `AdminCanvas.vue`：当 `blk.type === 'EditableSubTable'` 时渲染 `<EditableSubTable :readonly="!interactiveMode" ... />`；  
   - `DemoPreviewModal.vue`：当 `blk.type === 'EditableSubTable'` 时将 `formState[blk.props.subFieldKey || 'items']`（初始化为数组）双向绑定到 `<EditableSubTable :readonly="activePageMode === 'view'" />`，并在 `submitFormMock` / `submitModalForm` 组装请求体时自动带上所有 `EditableSubTable` 的 `subFieldKey` 数组。  
5. **新建 `backend/tests/test_006a1_editable_subtable.py`**（`<= 100` 行）：校验 `EditableSubTable.vue` 行数、导出与接线契约。

## 3. 严禁触碰的红线

- 严禁修改 `frontend/src/utils/frontendExporter.ts`、`frontend/src/utils/actionRunner.ts`（聚合公式与导出留到 `006a2`）。  
- 严禁修改 `backend/src/` 下任何业务文件。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`types/pde.ts` 的 `BlockType` 包含 `EditableSubTable`，`blockTemplates.ts` 提供对应模板。  
- `TC-02`：`frontend/src/components/EditableSubTable.vue` 存在且 `<= 200` 行，支持 `readonly` 禁用与 `update:modelValue` / `cell-change` 事件。  
- `TC-03`：`AdminCanvas.vue` 与 `DemoPreviewModal.vue` 已挂载 `EditableSubTable`；`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `006a1`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/006a1-editable-subtable-schema-and-ui.md`、`frontend/src/types/pde.ts`、`frontend/src/data/blockTemplates.ts`，切出分支 `feat/006a1-editable-subtable-schema-and-ui`。  
2. 并发新建 `frontend/src/components/EditableSubTable.vue`（严格 `<= 200` 行），更新 `types/pde.ts`、`blockTemplates.ts`、`AdminCanvas.vue`、`DemoPreviewModal.vue`，并新建 `backend/tests/test_006a1_editable_subtable.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。