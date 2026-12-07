---
depends_on: [008a1]
allowed_files:
- frontend/src/components/ReverseSyncModal.vue
- frontend/src/components/panels/BlockConfigPanel.vue
- frontend/src/views/PdeStudioView.vue
- backend/tests/test_008a2_reverse_sync_ui.py
max_files: 4
---

# 008a2：反向同步前端入口、Hook 下拉回填与 Diff 确认合入

- **状态**：InReview  
- **分支**：`feat/008a2-reverse-sync-ui-and-hooks`  
- **优先级**：P2

## 1. 背景与目标

`008a1` 已提供本地工程扫描接口。本单在工作台新增「反向同步」弹窗，将扫描到的本地 `*.logic.ts` 钩子自动回填到按钮属性面板的下拉选择中；若本地 `*.schema.json` 与 PDE 当前页存在差异，通过 `diffPageSchemas` \+ 勾选补丁确认后合入，并在合入前自动为 PDE 页面创建备份快照。

## 2. 精确改造契约

1. **新建 `frontend/src/components/ReverseSyncModal.vue`**（`<= 200` 行）：  
   - `props`: `{ token: string; currentPage: PdeSchema; allPages: PdeSchema[]; role: string }`  
   - `emits`: `(e: 'close'): void`、`(e: 'hooks-loaded', hooks: Array<{ name: string; source_file: string; kind: string; signature: string }>): void`、`(e: 'apply-local-schema', nextSchema: PdeSchema): void`  
   - 行为：  
     - 输入本地工程目录并点击「扫描本地工程」调用 `POST /api/v1/pde/reverse-sync-from-local`；  
     - 展示扫描到的前后端 Hook 清单并触发 `hooks-loaded`；  
     - 若扫描结果中存在与 `currentPage.meta.pageId` 匹配的本地 Schema，调用 `diffPageSchemas(currentPage, localSchema, allPages)` 展示差异补丁清单（复选框默认全选）；  
     - 非 `readonly` 角色点击「确认合入选中变更」时，调用 `applySelectedPatches(currentPage, chosen)` 并 `emit('apply-local-schema', nextSchema)`。  
2. **修改 `frontend/src/components/panels/BlockConfigPanel.vue`**（薄接入）：  
   - 新增可选 prop `availableHooks?: Array<{ name: string; source_file: string; signature?: string }>`；  
   - 当按钮 `actionConfig.actionType === 'hook'` 时，在原手填输入框旁/上方提供 `<datalist>` 或下拉选项，列出 `availableHooks` 供一键选择（仍兼容手动输入新钩子名）。  
3. **修改 `frontend/src/views/PdeStudioView.vue`**（薄接入）：  
   - 顶栏操作区（`role !== 'readonly'` 时）新增按钮「⇄ 反向同步」，打开 `ReverseSyncModal`；  
   - 维护 `scannedHooks = ref<...>([])`，传入 `BlockConfigPanel`；  
   - 处理 `@apply-local-schema`：合入前**先调用 `createPageVersion`** 写入备注 `"反向同步前自动备份"`，再替换当前页并调用 `saveCurrentPage`。  
4. **新建 `backend/tests/test_008a2_reverse_sync_ui.py`**（`<= 100` 行）：校验 `ReverseSyncModal.vue` 行数与自动快照备份接线。

## 3. 严禁触碰的红线

- 严禁未经用户勾选确认直接整页覆盖当前 Schema；严禁跳过合入前自动快照备份。  
- 严禁修改 `frontend/src/utils/schemaVersionDiff.ts` 与 `backend/src/` 下任何业务文件。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/src/components/ReverseSyncModal.vue` 存在且 `<= 200` 行，调用 `/api/v1/pde/reverse-sync-from-local` 并复用 `diffPageSchemas` / `applySelectedPatches`。  
- `TC-02`：`BlockConfigPanel.vue` 支持 `availableHooks` 候选选择；`PdeStudioView.vue` 合入本地 Schema 前先调用 `createPageVersion` 创建备份快照。  
- `TC-03`：`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `008a2`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/008a2-reverse-sync-ui-and-hooks.md`、`frontend/src/utils/schemaVersionDiff.ts`、`frontend/src/components/panels/BlockConfigPanel.vue`，切出分支 `feat/008a2-reverse-sync-ui-and-hooks`。  
2. 并发新建 `frontend/src/components/ReverseSyncModal.vue`（严格 `<= 200` 行），更新 `BlockConfigPanel.vue` 与 `PdeStudioView.vue`，并新建 `backend/tests/test_008a2_reverse_sync_ui.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。