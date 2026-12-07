---
ticket: "002d"
depends_on:
  - "002b"
allowed_files:
  - frontend/src/components/panels/FieldWideTableModal.vue
  - frontend/src/components/panels/DomainModelPanel.vue
  - frontend/src/views/PdeStudioView.vue
  - backend/tests/test_002d_parent_sync_wide.py
max_files: 4
---
# 002d-parent-sync-and-wide-table

- **状态**：InReview
- **提出日期**：2026-12-07
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `002d-parent-sync-and-wide-table`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/002d-parent-sync-and-wide-table.md`、`frontend/src/components/panels/DomainModelPanel.vue`、`frontend/src/views/PdeStudioView.vue`，并从 `main` 切出 `feat/002d-parent-sync-and-wide-table`。
2. 【第 2 轮并发改码 + 写考卷】新增 `frontend/src/components/panels/FieldWideTableModal.vue`（<= 160 行）与 `backend/tests/test_002d_parent_sync_wide.py`，按第 2~3 节契约修改 `DomainModelPanel.vue` 与 `PdeStudioView.vue`。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
1. 将「⇅ 从父页同步字段」从 `PdeStudioView.vue` 顶栏迁入 `DomainModelPanel.vue` 组件内，让字段同步操作聚焦在字段契约面板。
2. 为右侧窄栏的「平铺表格」提供「⤢ 展开宽屏编辑」弹窗，解决字段多时窄栏列挤、难批量编辑的问题。

## 2. 精确契约与修改指南（新文件 `<= 200` 行）

### 2.1 修改 `frontend/src/views/PdeStudioView.vue`
- 移除 `.studio-topbar .actions` 中的 `⇅ 从父页同步字段` 按钮；
- 在 `<DomainModelPanel ... />` 处补充传入 `:can-sync-parent="Boolean(currentPage.meta.parentPageId && role !== 'readonly')"` 与 `@sync-from-parent="handleSyncFromParent"`。

### 2.2 新增 `frontend/src/components/panels/FieldWideTableModal.vue`（`<= 160` 行）
- Props：`{ fields: EntityField[]; readOnly?: boolean; blocks?: PdeBlock[] }`
- Emits：`close`、`addField`、`removeField(key: string)`、`moveField(idx: number, delta: -1 | 1)`
- 宽屏弹窗（`88vw × 82vh`）展示完整平铺表格：支持分区过滤、多选复选框 + 挂载 `<FieldBatchToolbar>`、列包含「分区 / 中文名 / Key / 类型 / 组件 / 必填 / 状态 / 说明 / 排序与删除」。

### 2.3 修改 `frontend/src/components/panels/DomainModelPanel.vue`
- Props 新增 `canSyncParent?: boolean`，Emits 新增 `syncFromParent: []`。
- 在 `.hdr-ops`（或当前页分组头部）中：
  - 当 `canSyncParent` 为真时渲染「⇅ 从父页同步」按钮（`@click.stop="$emit('syncFromParent')"`）；
  - 在平铺表格模式下（`viewMode === 'table'`）增加「⤢ 展开」按钮打开 `showWideModal = true` 并挂载 `<FieldWideTableModal>`。

## 3. 允许修改文件与红线
- **允许新增**：`frontend/src/components/panels/FieldWideTableModal.vue`、`backend/tests/test_002d_parent_sync_wide.py`
- **允许修改**：`frontend/src/components/panels/DomainModelPanel.vue`、`frontend/src/views/PdeStudioView.vue`
- **严禁触碰**：`backend/src/`、历史测试、`frontend/src/App.vue`；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_002d_parent_sync_wide.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 检查 `PdeStudioView.vue` | 顶栏不再有 `⇅ 从父页同步字段` 按钮，改为向 `<DomainModelPanel>` 传入 `:can-sync-parent` 与 `@sync-from-parent` |
| TC-02 | 检查 `FieldWideTableModal.vue` | 文件 `<= 160` 行，包含宽屏表格、`FieldBatchToolbar`、`moveField` 与 `close` 事件 |
| TC-03 | 检查 `DomainModelPanel.vue` | 包含 `syncFromParent` emit、`⇅ 从父页同步` 按钮及「⤢ 展开」打开 `FieldWideTableModal` |
