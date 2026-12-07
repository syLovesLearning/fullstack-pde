---
depends_on: [005b2]
allowed_files:
- frontend/src/utils/excelDictHelper.ts
- frontend/src/utils/backendExporter.ts
- frontend/src/utils/frontendExporter.ts
- frontend/src/components/CodegenPreviewModal.vue
- backend/tests/test_006c1_excel_dict.py
max_files: 5
---

# 006c1：Excel 后端导出/导入接入项目字典转译与合法性校验

- **状态**：Approved  
- **分支**：`feat/006c1-excel-dict-validation-backend`  
- **优先级**：P1

## 1. 背景与目标

`backendExporter.ts` 已内置 `{slug}_excel.py`（使用 `openpyxl` 实现模板下载、全量导出与带行号错误定位的导入），但尚未感知 `EntityField.dictCode`。本单在现有引擎上增量接入项目字典：导出时自动把枚举 `value` 转译为中文 `label`，导入时反向校验中文 `label`（或合法 `value`）并映射回 `value`，非法枚举返回精确行号与可选值提示。

## 2. 精确改造契约

1. **新建 `frontend/src/utils/excelDictHelper.ts`**（`<= 150` 行）：  
   - 导出纯函数 `buildExcelDictMapsPython(fields: EntityField[], projectDicts: ProjectDictItem[] = []): string`：  
     - 扫描 `fields` 中含 `dictCode` 的字段，从 `projectDicts` 提取对应字典，生成 Python 常量 `DICT_VALUE_TO_LABEL: dict[str, dict[str, str]]` 与 `DICT_LABEL_TO_VALUE: dict[str, dict[str, str]]`；无绑定字典时输出空 dict `{}`。  
   - 导出纯函数 `buildExcelDictCoerceSnippet(): string`：返回供 `{slug}_excel.py` 使用的 Python 辅助函数 `_coerce_dict_value(raw, spec)` 与 `_format_dict_export(val, spec)`：  
     - 导出：若字段含 `dict_code` 且命中 `DICT_VALUE_TO_LABEL`，输出中文 `label`；  
     - 导入：允许填中文 `label` 或原 `value`，统一映射为 `value`；不合法时返回 `(None, f"字段「{spec['label']}」值无效({raw})，允许值: ...")`。  
2. **修改 `frontend/src/utils/backendExporter.ts`**（薄接入）：  
   - `generateBackendPageFiles(page, relatedPages?, sqlModels?, projectDicts?)` 与 `generateBackendProjectBundle(pages, sqlModels?, projectDicts?)` 增加可选末尾参数 `projectDicts?: ProjectDictItem[]`；  
   - 在生成 `{slug}_excel.py` 时，给 `FIELD_SPECS` 每项增加 `"dict_code": field.dictCode or ""`；注入 `buildExcelDictMapsPython` 与 `buildExcelDictCoerceSnippet`；在 `_coerce_cell_value` 和 `build_excel_bytes`（含模板提示行列出可选中文标签）中调用字典辅助函数。  
3. **修改 `frontend/src/utils/frontendExporter.ts` & `CodegenPreviewModal.vue`**（薄接入）：  
   - `generateProjectScaffoldBundle` 与 `generateSafeIncrementalBundle` 将 `projectDicts` 透传给 `generateBackendProjectBundle`；  
   - `CodegenPreviewModal.vue` 调用 `generateBackendPageFiles` 时传入 `props.projectDicts`。  
4. **新建 `backend/tests/test_006c1_excel_dict.py`**（`<= 100` 行）：校验 `excelDictHelper.ts` 行数及字典转译契约。

## 3. 严禁触碰的红线

- 严禁在生成的后端 Excel 代码中引入任何 ORM 或重型依赖（仅使用已有 `openpyxl` \+ Python 标准库）。  
- 严禁破坏不传 `projectDicts` 时的既有接口签名与兼容行为。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/src/utils/excelDictHelper.ts` 存在且 `<= 200` 行，导出 `buildExcelDictMapsPython` 与 `buildExcelDictCoerceSnippet`。  
- `TC-02`：`backendExporter.ts` 生成的 `{slug}_excel.py` 模板包含 `DICT_VALUE_TO_LABEL`、`DICT_LABEL_TO_VALUE` 与 `_coerce_dict_value` 调用，且未绑定字典时向后兼容。  
- `TC-03`：`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `006c1`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/006c1-excel-dict-validation-backend.md`、`frontend/src/components/CodegenPreviewModal.vue`，切出分支 `feat/006c1-excel-dict-validation-backend`。  
2. 并发新建 `frontend/src/utils/excelDictHelper.ts`（`<= 150` 行），对 `backendExporter.ts`、`frontendExporter.ts`、`CodegenPreviewModal.vue` 做薄接入，并新建 `backend/tests/test_006c1_excel_dict.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。