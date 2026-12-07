---
depends_on: [005c]
allowed_files:
- frontend/src/types/pde.ts
- frontend/src/data/elementComponentCatalog.ts
- frontend/src/utils/relationFormGenerator.ts
- frontend/src/components/RelationPickerModal.vue
- frontend/src/components/DemoPreviewModal.vue
- frontend/src/utils/frontendExporter.ts
- backend/tests/test_006b_relation_picker.py
max_files: 7
---

# 006b：N:1 关联主数据弹窗选择器组件（relation_picker）全链路

- **状态**：Approved  
- **分支**：`feat/006b-relation-picker-component`  
- **优先级**：P1

## 1. 背景与目标

涉及客户、供应商、物料、组织等主数据关联时，仅靠普通下拉或外键 ID 无法满足 B 端检索需求，需要「弹窗关键字检索 \+ 选中回填显示值/隐藏 ID/关联属性」的标准组件。本单新增 `relation_picker` 组件类型，并与 `004c` 关系表单生成、演示弹窗及 Vue3 代码导出打通。

## 2. 精确改造契约

1. **`frontend/src/types/pde.ts`**：  
   - `UiComponentType` 联合类型新增 `'relation_picker'`；  
   - `UiComponentProps` 新增可选字段：`relationTargetTable?: string; relationValueField?: string; relationDisplayField?: string; backfillMap?: Record<string, string>;`。  
2. **`frontend/src/data/elementComponentCatalog.ts`**：  
   - 在 `ELEMENT_COMPONENT_CATALOG` 新增 `relation_picker` 条目（`label: '关联主数据弹窗 (relation_picker)'`、`shortLabel: '主数据弹窗'`、`elTag: 'PdeRelationPicker'`、`defaultDataType: 'string'`）。  
3. **`frontend/src/utils/relationFormGenerator.ts`**：  
   - `toEntityField` 命中 `N:1` 关系时，默认将 `field.uiComponent` 设为 `'relation_picker'`（替代原 `'select'`），并填充 `field.uiProps = { relationTargetTable: rel.target_table, relationValueField: rel.target_field || 'id', relationDisplayField: rel.display_field || 'name' }`，同时保留 `apiSource` 定义。  
4. **新建 `frontend/src/components/RelationPickerModal.vue`**（`<= 190` 行）：  
   - `props`: `{ visible: boolean; title?: string; targetTable: string; valueField?: string; displayField?: string; rows?: Record<string, any>[] }`  
   - `emits`: `(e: 'close'): void` 与 `(e: 'select', row: Record<string, any>): void`  
   - 行为：无外部 `rows` 时自动生成 6 条带 `id`、`code`、`name`、`level`、`status` 的仿真主数据；支持关键字实时筛选、点击表格行或「选择」按钮触发 `select` 并关闭弹窗。  
5. **`frontend/src/components/DemoPreviewModal.vue` & `frontend/src/utils/frontendExporter.ts`**（薄接入）：  
   - `DemoPreviewModal.vue`：表单字段 `uiComponent === 'relation_picker'` 渲染为只读输入框 \+ 「🔍 选择」按钮（只读态禁用），点击打开 `RelationPickerModal`，选中后回填 `formState[fk]`（取 `relationValueField` 或 `displayField`）、按 `backfillMap` 回填其他目标字段，并触发 `onFieldTrigger(..., 'onChange')`；  
   - `frontendExporter.ts`：`renderElementControlHtml` 遇到 `relation_picker` 时生成 `<el-input readonly placeholder="请选择..."><template #append><el-button :disabled="..." @click="logic.onPick_<fk>?.(ctx)">选择</el-button></template></el-input>`，并在 `generateCoreRuntimeFiles` 中不破坏现有导出签名。  
6. **新建 `backend/tests/test_006b_relation_picker.py`**（`<= 100` 行）：校验 `relation_picker` 全链路契约。

## 3. 严禁触碰的红线

- 严禁修改 `backend/src/` 下任何业务文件与 `frontend/src/utils/sqlDdlParser.ts`。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`types/pde.ts` 与 `elementComponentCatalog.ts` 包含 `relation_picker` 定义及 `backfillMap` 配置项。  
- `TC-02`：`relationFormGenerator.ts` 命中 `N:1` 关系时默认生成 `uiComponent = 'relation_picker'`；`RelationPickerModal.vue` 存在且 `<= 200` 行。  
- `TC-03`：`DemoPreviewModal.vue` 与 `frontendExporter.ts` 已接入 `relation_picker`；`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `006b`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/006b-relation-picker-component.md`、`frontend/src/types/pde.ts`、`frontend/src/data/elementComponentCatalog.ts`、`frontend/src/utils/relationFormGenerator.ts`，切出分支 `feat/006b-relation-picker-component`。  
2. 并发新建 `frontend/src/components/RelationPickerModal.vue`（严格 `<= 190` 行），更新 `types/pde.ts`、`elementComponentCatalog.ts`、`relationFormGenerator.ts`、`DemoPreviewModal.vue`、`frontendExporter.ts`，并新建 `backend/tests/test_006b_relation_picker.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。