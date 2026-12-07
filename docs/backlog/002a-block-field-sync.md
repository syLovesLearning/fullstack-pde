---
ticket: "002a"
depends_on: []
allowed_files:
  - frontend/src/views/PdeStudioView.vue
  - frontend/src/components/panels/BlockConfigPanel.vue
  - backend/tests/test_002a_block_field_sync.py
max_files: 3
---
# 002a-block-field-sync

- **状态**：InReview
- **提出日期**：2026-12-07
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `002a-block-field-sync`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/002a-block-field-sync.md`、`frontend/src/components/panels/BlockConfigPanel.vue`、`frontend/src/views/PdeStudioView.vue`，并从 `main` 切出 `feat/002a-block-field-sync`。
2. 【第 2 轮并发改码 + 写考卷】严格按第 2~3 节契约修改 `PdeStudioView.vue`、`BlockConfigPanel.vue`，并新增 `backend/tests/test_002a_block_field_sync.py` 覆盖 `TC-01 ~ TC-03`。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
解决同页内「表格字段迁移到表单/筛选栏/详情卡」需要逐个手动勾选的痛点，并支持按字段契约顺序一键对齐。

## 2. 精确契约与修改指南

### 2.1 修改 `frontend/src/views/PdeStudioView.vue`
- 在 `<BlockConfigPanel ... />` 处补充传入 `:all-blocks="currentPage.blocks"`（仅 1 行属性绑定，严禁改动其他逻辑）。

### 2.2 修改 `frontend/src/components/panels/BlockConfigPanel.vue`
- `defineProps` 扩展为：`{ block?: PdeBlock; availableFields: EntityField[]; allBlocks?: PdeBlock[] }`。
- 新增辅助函数 `getBlockFieldKeys(b: PdeBlock): string[]`：按 `b.type` 读取 `columns` / `formFields` / `displayFields` / `fields`（确保返回 `string[]`）。
- 新增计算属性 `syncSourceBlocks`：从 `props.allBlocks || []` 过滤出 `b.id !== props.block?.id`、`['FilterBar', 'DataTable', 'FormSection', 'DetailCard'].includes(b.type)` 且 `getBlockFieldKeys(b).length > 0` 的区块。
- 新增两个方法：
  1. `syncFromBlock(sourceBlockId: string, mode: 'append' | 'replace')`：
     - 从 `syncSourceBlocks` 找到目标源区块的 `keys = getBlockFieldKeys(src)`；
     - `mode === 'replace'`：直接将当前区块 `props.block.props[listKey()] = [...keys]`；
     - `mode === 'append'`：保留当前已勾选字段，按源区块顺序追加未包含的 key（去重）。
  2. `alignFieldsOrder()`：
     - 按 `props.availableFields` 的先后顺序重排 `props.block.props[listKey()]`（仅保留已勾选的 key，不增删）。
- **UI 入口**（在 `.bind-ops` 区域内）：
  - 若 `syncSourceBlocks.length > 0`，显示紧凑的同步控件：下拉选择源区块 `syncTargetId` + 「增量同步」按钮（`@click="syncFromBlock(syncTargetId, 'append')"`）+ 「覆盖同步」按钮（`@click="syncFromBlock(syncTargetId, 'replace')"`）；
  - 增加「按契约排序」按钮（`@click="alignFieldsOrder"`）。

## 3. 允许修改文件与红线
- **允许新增**：`backend/tests/test_002a_block_field_sync.py`
- **允许修改**：`frontend/src/views/PdeStudioView.vue`、`frontend/src/components/panels/BlockConfigPanel.vue`
- **严禁触碰**：`backend/src/`、历史测试、`frontend/src/App.vue`、`DomainModelPanel.vue`；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_002a_block_field_sync.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 检查 `PdeStudioView.vue` 传参 | 向 `<BlockConfigPanel>` 传入 `:all-blocks="currentPage.blocks"` |
| TC-02 | 检查 `BlockConfigPanel.vue` 同步逻辑 | 定义 `allBlocks` prop、`syncSourceBlocks`、`syncFromBlock`（含 `'append'` / `'replace'`）与 `alignFieldsOrder` |
| TC-03 | 检查 `BlockConfigPanel.vue` 模板按钮 | 渲染「增量同步」「覆盖同步」与「按契约排序」操作入口 |
