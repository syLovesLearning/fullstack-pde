---
depends_on: [005a]
allowed_files:
- frontend/src/types/pde.ts
- frontend/src/components/panels/FieldUiPropsEditor.vue
- frontend/src/components/panels/DomainModelPanel.vue
- frontend/src/components/DemoPreviewModal.vue
- frontend/src/utils/mockApiEngine.ts
- frontend/src/views/PdeStudioView.vue
- backend/tests/test_005b1_dict_binding.py
max_files: 7
---

# 005b1：字段字典绑定（dictCode）属性面板与演示态/Mock 联动

- **状态**：Approved  
- **分支**：`feat/005b1-field-dict-binding-and-preview`  
- **优先级**：P0

## 1. 背景与目标

目前 `FieldUiPropsEditor.vue` 与 `DemoPreviewModal.vue` 的下拉选项存在硬编码（“标准选项A / 特批选项B”），无法复用 `005a` 维护的项目级字典。本单打通 `EntityField.dictCode` 从属性面板配置到演示弹窗动态选项、表格彩色 Tag 及 Mock 采样的全链路。

## 2. 精确改造契约

1. **`frontend/src/types/pde.ts`**：在 `EntityField` 接口中新增可选字段 `dictCode?: string;`。  
2. **`frontend/src/views/PdeStudioView.vue`**：  
   - 新增响应式状态 `const projectDicts = ref<ProjectDictItem[]>([])`；  
   - 在 `loadProjectPages(projectId)` 成功后并发/顺带调用 `listProjectDicts(props.token, projectId)`（失败静默置空数组）；  
   - 监听 `PageMenuSidebar` 的 `@dicts-updated="(list) => (projectDicts = list)"`；  
   - 将 `:project-dicts="projectDicts"` 传入 `DomainModelPanel` 与 `DemoPreviewModal`。  
3. **`frontend/src/components/panels/DomainModelPanel.vue` & `FieldUiPropsEditor.vue`**：  
   - `DomainModelPanel` 新增可选 prop `projectDicts?: ProjectDictItem[]` 并透传给 `FieldUiPropsEditor`；  
   - `FieldUiPropsEditor` 在 `meta.hasOptions` 区块顶部增加「绑定项目字典 (dictCode)」`<select>`：空选项为「手动维护静态选项」，其余列出 `projectDicts`（展示 `${d.dict_name} (${d.dict_code})`）；选中后设置 `field.dictCode = val || undefined`；已绑定字典时在下方展示选项彩色预览徽章，不再强制要求手填文本选项。  
4. **`frontend/src/components/DemoPreviewModal.vue` & `frontend/src/utils/mockApiEngine.ts`**：  
   - `DemoPreviewModal` 接收可选 prop `projectDicts?: ProjectDictItem[]`；  
   - 新增辅助函数 `resolveFieldDictOptions(pg, fk)` 与 `resolveDictTag(pg, fk, rawVal)`：  
     - 表单 `<select>` 优先渲染绑定字典的 `options`（`value` / `label`），未绑定时回退 `field.uiProps?.options`，最后回退原有默认选项；  
     - `DataTable` 单元格若该列字段绑定了 `dictCode` 且命中字典项，渲染带颜色样式的 `<span class="dict-tag" :class="tag.color">{{ tag.label }}</span>`（定义 `blue`/`green`/`amber`/`red`/`gray` 5 组样式），未命中时回退原文展示。  
   - `mockApiEngine.ts`：`generateSingleMockRow(fields, index, projectDicts?)` 与 `generateMockDataset(page, count = 5, projectDicts?)` 增加可选 `projectDicts` 参数；若字段含 `dictCode` 且字典存在非空 `options`，优先取 `options[index % options.length].value`；`DemoPreviewModal` 调用 `generateMockDataset` 时传入 `props.projectDicts`。  
5. **新建 `backend/tests/test_005b1_dict_binding.py`**（`<= 100` 行）：校验契约与向后兼容性。

## 3. 严禁触碰的红线

- 严禁修改 `frontend/src/utils/frontendExporter.ts`、`frontend/src/utils/backendExporter.ts`（代码导出留到 `005b2`）。  
- 严禁修改 `backend/src/` 下任何业务文件。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/src/types/pde.ts` 的 `EntityField` 包含 `dictCode?: string`；`FieldUiPropsEditor.vue` 支持绑定 `field.dictCode`。  
- `TC-02`：`DemoPreviewModal.vue` 接收 `projectDicts` 并实现字典选项动态渲染与 5 色 `dict-tag` 样式；`mockApiEngine.ts` 的 `generateMockDataset` 支持可选 `projectDicts` 参数。  
- `TC-03`：`python scripts/verify.py`（含 `vue-tsc`、`vite build`、`pytest`、`LINE_LIMIT`）全部通过。

严格按 `AGENTS.md` 执行 `005b1`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/005b1-field-dict-binding-and-preview.md`、`frontend/src/types/pde.ts`、`frontend/src/components/panels/FieldUiPropsEditor.vue`、`frontend/src/components/panels/DomainModelPanel.vue`、`frontend/src/utils/mockApiEngine.ts`，切出分支 `feat/005b1-field-dict-binding-and-preview`。  
2. 读取 `frontend/src/views/PdeStudioView.vue` 与 `frontend/src/components/DemoPreviewModal.vue` 目标片段，并发完成全部 6 个前端文件改造与 `backend/tests/test_005b1_dict_binding.py` 编写（落实 `TC-01 ~ TC-03`）。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。