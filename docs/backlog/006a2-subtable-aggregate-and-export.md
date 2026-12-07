---
depends_on: [006a1, 005c]
allowed_files:
- frontend/src/utils/subtableCompute.ts
- frontend/src/utils/actionRunner.ts
- frontend/src/utils/frontendExporter.ts
- frontend/src/components/DemoPreviewModal.vue
- backend/tests/test_006a2_subtable_aggregate.py
max_files: 5
---

# 006a2：子表行内/主表聚合公式（SUM/COUNT）与前端代码导出

- **状态**：Approved  
- **分支**：`feat/006a2-subtable-aggregate-and-export`  
- **优先级**：P1

## 1. 背景与目标

`006a1` 已落地 `EditableSubTable` 行内编辑，但尚未支持行内公式（如 `row.qty * row.unit_price`）与主表聚合汇总（如 `SUM(items.amount)`、`COUNT(items)`），且 `frontendExporter.ts` 尚未导出 Element Plus 可编辑子表代码。本单通过新建独立计算与导出辅助模块 `subtableCompute.ts` 完成闭环。

## 2. 精确改造契约

1. **新建 `frontend/src/utils/subtableCompute.ts`**（`<= 180` 行）：  
   - 导出纯函数 `evaluateAggregateExpression(expr: string, formState: Record<string, any>, precision = 2): number | undefined`：  
     - 支持 `SUM(arrKey.fieldKey)`、`COUNT(arrKey)`、`AVG(arrKey.fieldKey)` 语法（空数组或缺失数组安全返回 `0`，禁止使用 `eval`）；  
     - 将表达式中的聚合函数替换为数值后再复用四则运算求值。  
   - 导出纯函数 `recomputeSubtableRows(rows: Record<string, any>[], subFields: EntityField[]): void`：对 `sourceType === 'computed'` 且表达式含 `row.` 前缀的子表列逐行重算（按 `precision` 保留小数）。  
   - 导出纯函数 `renderEditableSubTableVue(blk: PdeBlock, fieldMap: Map<string, EntityField>): string`：生成 Element Plus `<el-table>` 行内可编辑组件代码（含「+ 新增行」按钮、各列 `<el-input>`/`<el-input-number>`/`<el-select>`/`<el-date-picker>` 与「删除」操作列，受 `ctx.mode === 'view'` 只读控制）。  
2. **`frontend/src/utils/actionRunner.ts`**（薄接入）：  
   - 在 `runComputedFields` 中，若 `computeSpec.expression` 包含 `SUM(`、`COUNT(` 或 `AVG(`，优先调用 `evaluateAggregateExpression` 计算并写回 `ctx.formState[f.key]`。  
3. **`frontend/src/components/DemoPreviewModal.vue`**（薄接入）：  
   - 在 `EditableSubTable` 触发 `@update:modelValue` 或 `@cell-change` 时，先调用 `recomputeSubtableRows`，再调用 `runComputedFields` 实时刷新主表聚合字段（如总金额）。  
4. **`frontend/src/utils/frontendExporter.ts`**（薄接入）：  
   - 在 `renderBlockVue` 中遇到 `blk.type === 'EditableSubTable'` 时，委派 `renderEditableSubTableVue(blk, fieldMap)`；在 `usePdePage.ts` 的 `recomputeAll` 模板内补充 `SUM(...)`/`COUNT(...)` 支持。  
5. **新建 `backend/tests/test_006a2_subtable_aggregate.py`**（`<= 100` 行）：校验 `subtableCompute.ts` 行数、导出符号及接线。

## 3. 严禁触碰的红线

- 严禁修改 `frontend/src/components/EditableSubTable.vue` 核心交互结构与 `backend/src/` 业务代码。  
- 严禁在 `subtableCompute.ts` 中引入 `eval`。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/src/utils/subtableCompute.ts` 存在且 `<= 200` 行，导出 `evaluateAggregateExpression`、`recomputeSubtableRows`、`renderEditableSubTableVue`，且不包含 `eval(`。  
- `TC-02`：`actionRunner.ts` 已接入聚合表达式求值；`frontendExporter.ts` 已对 `EditableSubTable` 委派导出；`DemoPreviewModal.vue` 在子表变更时触发主表重算。  
- `TC-03`：`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `006a2`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/006a2-subtable-aggregate-and-export.md`、`frontend/src/utils/actionRunner.ts`、`frontend/src/utils/previewRuntime.ts`，切出分支 `feat/006a2-subtable-aggregate-and-export`。  
2. 并发新建 `frontend/src/utils/subtableCompute.ts`（`<= 180` 行），对 `actionRunner.ts`、`frontendExporter.ts`、`DemoPreviewModal.vue` 做薄接入，并新建 `backend/tests/test_006a2_subtable_aggregate.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。