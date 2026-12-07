---
depends_on: [005b1]
allowed_files:
- frontend/src/utils/dictExporter.ts
- frontend/src/utils/frontendExporter.ts
- frontend/src/components/CodegenPreviewModal.vue
- frontend/src/views/PdeStudioView.vue
- backend/tests/test_005b2_dict_export.py
max_files: 5
---

# 005b2：字段字典向前端代码导出穿透

- **状态**：InReview  
- **分支**：`feat/005b2-dict-codegen-export`  
- **优先级**：P0

## 1. 背景与目标

`005b1` 已完成工作台与演示态的字典联动，但导出的 Vue3 \+ Element Plus 代码仍未携带项目字典定义与彩色 `el-tag` 渲染。本单通过新建独立导出模块 `dictExporter.ts`（`<= 160` 行），将项目字典无侵入接入脚手架与全栈增量包导出。

## 2. 精确改造契约

1. **新建 `frontend/src/utils/dictExporter.ts`**（`<= 160` 行）：  
   - 导出纯函数 `generateFrontendDictFile(projectDicts: ProjectDictItem[] = []): string`：生成 `src/pde-runtime/projectDicts.ts` 源码，包含：  
     - `export const PROJECT_DICTS: Record<string, Array<{ value: string; label: string; color: string }>> = ...`  
     - `export function getDictOptions(code: string)`  
     - `export function getDictLabel(code: string, val: unknown): string`  
     - `export function getDictTagType(code: string, val: unknown): 'primary' | 'success' | 'warning' | 'danger' | 'info'`（映射规则：`blue->primary`, `green->success`, `amber->warning`, `red->danger`, `gray->info`）  
   - 导出纯函数 `renderDictSelectHtml(fk: string, label: string, dictCode: string, modelExpr: string, disabledExpr: string, changeHandler: string, multiple = false): string`：生成动态 `<el-select>` \+ `<el-option v-for="o in getDictOptions('...')" :key="o.value" :label="o.label" :value="o.value" />`。  
   - 导出纯函数 `renderDictTableColHtml(col: string, label: string, dictCode: string): string`：生成 `<el-table-column prop="..." label="..." min-width="130"><template #default="{ row }"><el-tag :type="getDictTagType('...', row[...])">{{ getDictLabel('...', row[...]) }}</el-tag></template></el-table-column>`。  
2. **修改 `frontend/src/utils/frontendExporter.ts`**（薄接入）：  
   - `generateCoreRuntimeFiles(projectDicts?: ProjectDictItem[])`、`generateProjectScaffoldBundle(pages, projectDicts?)`、`generateSafeIncrementalBundle(pages, projectDicts?)` 增加可选末尾参数 `projectDicts`，并在生成文件集中写入 `'src/pde-runtime/projectDicts.ts': generateFrontendDictFile(projectDicts)`；  
   - `renderElementControlHtml` 中若 `f?.dictCode` 且组件为 `select`/`multi_select`，直接委派 `renderDictSelectHtml`；  
   - `renderBlockVue` 的 `DataTable` 列渲染中若 `fieldMap.get(c)?.dictCode` 存在，直接委派 `renderDictTableColHtml`；  
   - 若当前页存在任意字段含 `dictCode`，在 `buildPageNodeBundle` 生成的 `<script setup lang="ts">` 顶部自动引入 `import { getDictOptions, getDictLabel, getDictTagType } from '@/pde-runtime/projectDicts';`。  
3. **修改 `CodegenPreviewModal.vue` 与 `PdeStudioView.vue`**：  
   - `CodegenPreviewModal` 接收可选 prop `projectDicts?: ProjectDictItem[]`，传给 `generateCoreRuntimeFiles` / `generateProjectScaffoldBundle` / `generateSafeIncrementalBundle`，并在左侧基建文件列表展示 `src/pde-runtime/projectDicts.ts`；  
   - `PdeStudioView.vue` 向 `CodegenPreviewModal` 传入 `:project-dicts="projectDicts"`。  
4. **新建 `backend/tests/test_005b2_dict_export.py`**（`<= 100` 行）：校验 `dictExporter.ts` 行数、导出符号及接线完整性。

## 3. 严禁触碰的红线

- 严禁修改 `frontend/src/utils/backendExporter.ts`（后端 Excel 字典校验留到 `006c1`）。  
- 严禁破坏 `frontendExporter.ts` 现有无参/单参调用的向后兼容性。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/src/utils/dictExporter.ts` 存在且 `<= 200` 行，导出 `generateFrontendDictFile`、`renderDictSelectHtml`、`renderDictTableColHtml`。  
- `TC-02`：`frontendExporter.ts` 在生成包中输出 `src/pde-runtime/projectDicts.ts`，并仅在页面存在 `dictCode` 字段时按需引入字典辅助函数（兼容无字典页面）。  
- `TC-03`：`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `005b2`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/005b2-dict-codegen-export.md`、`frontend/src/components/CodegenPreviewModal.vue`、`frontend/src/views/PdeStudioView.vue`，切出分支 `feat/005b2-dict-codegen-export`。  
2. 并发新建 `frontend/src/utils/dictExporter.ts`（`<= 160` 行），对 `frontendExporter.ts`、`CodegenPreviewModal.vue`、`PdeStudioView.vue` 做薄接入，并新建 `backend/tests/test_005b2_dict_export.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。