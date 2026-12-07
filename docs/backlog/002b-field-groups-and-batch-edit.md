---
ticket: "002b"
depends_on: []
allowed_files:
  - frontend/src/types/pde.ts
  - frontend/src/components/panels/FieldBatchToolbar.vue
  - frontend/src/components/panels/DomainModelPanel.vue
  - frontend/src/views/PdeStudioView.vue
  - backend/tests/test_002b_field_groups.py
max_files: 5
---
# 002b-field-groups-and-batch-edit

- **状态**：Approved
- **提出日期**：2026-12-07
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `002b-field-groups-and-batch-edit`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/002b-field-groups-and-batch-edit.md`、`frontend/src/types/pde.ts`、`frontend/src/components/panels/DomainModelPanel.vue`、`frontend/src/views/PdeStudioView.vue`，并从 `main` 切出 `feat/002b-field-groups-and-batch-edit`。
2. 【第 2 轮并发改码 + 写考卷】严格按第 2~3 节契约修改 `pde.ts`、`DomainModelPanel.vue`、`PdeStudioView.vue`，新增 `FieldBatchToolbar.vue`（<= 150 行）与 `backend/tests/test_002b_field_groups.py`（覆盖 `TC-01 ~ TC-03`）。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
解决单据字段达到 20~50+ 个时“长列表难定位、逐行改状态/必填/分组极耗时”的问题，在字段契约中引入**分区（`group`）筛选**与**多选批量维护工具栏**。

## 2. 精确契约与修改指南（新文件 `<= 200` 行）

### 2.1 修改 `frontend/src/types/pde.ts`
- 在 `EntityField` 接口中追加可选字段：
  - `group?: string;`（字段所属业务分区，如 `"基础信息"`、`"招采节点"`、`"时间与状态"`）

### 2.2 新增 `frontend/src/components/panels/FieldBatchToolbar.vue`（`<= 150` 行）
- Props：`{ selectedCount: number; blocks: PdeBlock[]; groupSuggestions: string[] }`
- Emits：`setGroup(group: string)`、`setStatus(status: FieldStatusState)`、`setRequired(val: boolean)`、`bindToBlock(blockId: string)`、`clearSelection()`
- 当 `selectedCount > 0` 时展示紧凑批量操作条：
  - 显示 `已选 {{ selectedCount }} 项` + 「清空」按钮；
  - 分区输入/选择 + 「应用分区」按钮（触发 `setGroup`）；
  - 状态下拉（`confirmed` / `pending_api` / `pending_confirm` / `deprecated`）直接触发 `setStatus`；
  - 「设为必填」「设为选填」按钮（触发 `setRequired`）；
  - 目标区块下拉（过滤 `FilterBar | DataTable | FormSection | DetailCard`）+ 「+ 批量绑定」按钮（触发 `bindToBlock`）。

### 2.3 修改 `frontend/src/components/panels/DomainModelPanel.vue` & `PdeStudioView.vue`
- `PdeStudioView.vue` 向 `<DomainModelPanel>` 补充传入 `:blocks="currentPage.blocks"`（1 行绑定）。
- `DomainModelPanel.vue`：
  - props 增加 `blocks?: PdeBlock[]`；
  - 新增 `activeGroupFilter`（`""` 为全部，否则按 `f.group || '未分组'` 过滤）与 `selectedKeys = ref<string[]>([])`；
  - 在平铺表格头部/上方渲染分区筛选胶囊（全部 / 各分区名 + 未分组）与 `<FieldBatchToolbar>`；
  - 平铺表格增加「分区」列（`<input v-model="f.group" ... placeholder="如:基础信息" />`）与左侧多选复选框（`grp.isCurrent` 时可用，支持表头全选当前过滤行）；
  - 实现 `batchBindToBlock(blockId)`：将 `selectedKeys` 按当前字段顺序增量追加到目标区块对应属性（`columns` / `formFields` / `displayFields` / `fields`）中，去重。

## 3. 允许修改文件与红线
- **允许新增**：`frontend/src/components/panels/FieldBatchToolbar.vue`、`backend/tests/test_002b_field_groups.py`
- **允许修改**：`frontend/src/types/pde.ts`、`frontend/src/components/panels/DomainModelPanel.vue`、`frontend/src/views/PdeStudioView.vue`
- **严禁触碰**：`backend/src/`、历史测试、`frontend/src/App.vue`；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_002b_field_groups.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 检查 `pde.ts` 与 `PdeStudioView.vue` | `EntityField` 含 `group?: string`，`<DomainModelPanel>` 传入 `:blocks="currentPage.blocks"` |
| TC-02 | 检查 `FieldBatchToolbar.vue` | 文件 `<= 150` 行，包含 `setGroup`、`setStatus`、`setRequired`、`bindToBlock` 事件与操作按钮 |
| TC-03 | 检查 `DomainModelPanel.vue` | 包含分区过滤 `activeGroupFilter`、多选 `selectedKeys`、平铺表格 `f.group` 输入框与 `<FieldBatchToolbar` 挂载 |
