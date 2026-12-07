---
depends_on: [006c1]
allowed_files:
- frontend/src/data/buttonPresets.ts
- frontend/src/utils/excelFrontendSnippet.ts
- frontend/src/utils/frontendExporter.ts
- frontend/src/components/DemoPreviewModal.vue
- backend/tests/test_006c2_excel_frontend.py
max_files: 5
---

# 006c2：Excel 前端导入/导出按钮预设、弹窗代码生成与演示态模拟

- **状态**：InReview  
- **分支**：`feat/006c2-excel-buttons-and-import-modal`  
- **优先级**：P1

## 1. 背景与目标

后端已具备 `/excel/template`、`/excel/export`、`/excel/import` 全套接口，但前端按钮模板库、生成的 Vue3 列表页与演示弹窗尚缺一键导出 Excel 与批量上传导入（含错误行回显表）的开箱即用交互。本单打通前端 Excel 导出/导入最后一公里。

## 2. 精确改造契约

1. **`frontend/src/data/buttonPresets.ts`**：  
   - 在 `BUTTON_PRESETS` 新增 2 个标准预设：  
     - `导出 Excel`：`variant: 'default'`，`actionConfig: { actionType: 'uiAction', uiCommand: 'exportStream' }`，`targetApi: 'GET /api/<slug>/excel/export'`；  
     - `导入 Excel`：`variant: 'default'`，`actionConfig: { actionType: 'uiAction', uiCommand: 'importExcel' }`，`targetApi: 'POST /api/<slug>/excel/import'`（若 `types/pde.ts` 的 `uiCommand` 联合类型需要放宽，可直接复用 `actionType: 'hook'` 或用 `apiUrl` 标识以避免改动 `types/pde.ts`；本单约定 `导入 Excel` 使用 `actionConfig: { actionType: 'apiRequest', apiMethod: 'POST', apiUrl: '/api/excel/import', payloadMode: 'form' }`，`导出 Excel` 使用 `actionConfig: { actionType: 'uiAction', uiCommand: 'exportStream' }`，无需改动 `types/pde.ts`）。  
2. **新建 `frontend/src/utils/excelFrontendSnippet.ts`**（`<= 180` 行）：  
   - 导出纯函数 `hasExcelButtons(page: PdeSchema): { hasExport: boolean; hasImport: boolean }`：扫描页面 `ButtonBar` 按钮文案含「导出 Excel」/「导入 Excel」或 `uiCommand === 'exportStream'` / `apiUrl` 含 `/excel/import`。  
   - 导出纯函数 `renderExcelImportModalVue(slug: string): string`：生成 Element Plus `<el-dialog>` 模板片段，包含：下载导入模板链接（`/api/${slug}/excel/template`）、`<el-upload>` 文件上传控件、导入汇总统计（新增/更新/错误数）及错误行表格（行号 `row` / 字段 `field` / 错误原因 `message`）。  
   - 导出纯函数 `renderExcelScriptSnippet(slug: string): string`：生成前端触发下载 `/api/${slug}/excel/export` 与打开导入弹窗、上传成功后自动 `ctx.reloadTable()` 的脚本片段。  
   - 导出纯函数 `exportRowsAsCsvDownload(filename: string, columns: string[], fields: EntityField[], rows: Record<string, any>[], projectDicts?: ProjectDictItem[]): void`：供演示态一键下载带 BOM 的 UTF-8 CSV 样例文件（字典字段自动转译中文 `label`）。  
3. **修改 `frontend/src/utils/frontendExporter.ts`**（薄接入）：  
   - 在 `buildPageNodeBundle` 中调用 `hasExcelButtons(page)`，若包含导出或导入按钮，自动拼入 `renderExcelImportModalVue` 与 `renderExcelScriptSnippet`。  
4. **修改 `frontend/src/components/DemoPreviewModal.vue`**（薄接入）：  
   - 点击「导出 Excel」按钮时调用 `exportRowsAsCsvDownload` 下载当前筛选后的 Mock 数据 CSV 并写入右侧接口日志；  
   - 点击「导入 Excel」按钮时生成一条模拟导入校验日志（含 `inserted: 2, updated: 1, errors: [{ row: 4, field: ..., message: '示例校验错误' }]`）并弹出 Toast 提示，方便业务方直观演示。  
5. **新建 `backend/tests/test_006c2_excel_frontend.py`**（`<= 100` 行）：校验 `excelFrontendSnippet.ts` 行数、导出符号及接线。

## 3. 严禁触碰的红线

- 严禁修改 `frontend/src/types/pde.ts`、`frontend/src/utils/backendExporter.ts`、`backend/src/` 下任何业务文件。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/src/utils/excelFrontendSnippet.ts` 存在且 `<= 200` 行，导出 `hasExcelButtons`、`renderExcelImportModalVue`、`renderExcelScriptSnippet`、`exportRowsAsCsvDownload`。  
- `TC-02`：`buttonPresets.ts` 包含「导出 Excel」与「导入 Excel」预设；`frontendExporter.ts` 与 `DemoPreviewModal.vue` 已完成接入。  
- `TC-03`：`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `006c2`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/006c2-excel-buttons-and-import-modal.md`、`frontend/src/data/buttonPresets.ts`，切出分支 `feat/006c2-excel-buttons-and-import-modal`。  
2. 并发新建 `frontend/src/utils/excelFrontendSnippet.ts`（`<= 180` 行），更新 `buttonPresets.ts`、`frontendExporter.ts`、`DemoPreviewModal.vue`，并新建 `backend/tests/test_006c2_excel_frontend.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。