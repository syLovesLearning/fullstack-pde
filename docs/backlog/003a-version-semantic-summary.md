---
ticket: "003a"
depends_on: []
allowed_files:
  - frontend/src/components/VersionDiffModal.vue
  - frontend/src/views/PdeStudioView.vue
  - backend/tests/test_003a_version_summary.py
max_files: 3
---
# 003a-version-semantic-summary

- **状态**：InReview
- **提出日期**：2026-12-07
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `003a-version-semantic-summary`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/003a-version-semantic-summary.md`、`frontend/src/components/VersionDiffModal.vue`、`frontend/src/views/PdeStudioView.vue`，并从 `main` 切出 `feat/003a-version-semantic-summary`。
2. 【第 2 轮并发改码 + 写考卷】严格按第 2~3 节契约修改 `VersionDiffModal.vue` 与 `PdeStudioView.vue`，新增 `backend/tests/test_003a_version_summary.py`（覆盖 `TC-01 ~ TC-03`）。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
优化版本管理弹窗：解决目前版本列表只有冰冷版本号、保存快照需手动填说明、以及业务用户看不懂版本变化的问题。

## 2. 精确契约与修改指南

### 2.1 修改 `frontend/src/components/VersionDiffModal.vue`
- **快捷里程碑标签 + 保存快照**：
  - 在顶部或侧边栏保存区提供快捷标签输入/选择（`snapshotNote` 默认可点选 `初稿` / `评审定稿` / `AI改前备份`），点击「+ 保存当前为新快照」时向外 emit `('create-snapshot', snapshotNote)`。
- **版本列表语义摘要徽标**：
  - 在左侧 `.ver-row` 中，为每个历史版本计算与相邻上一版本（或当前工作区）的轻量统计 `versionSummary(idx)`（例如 `fields: N 个 · blocks: M 块`，以及相比上一版的 `+X / -Y` 增减提示），直接展示在 `.ver-meta` 下方，无需点进 Diff 即可看清变化规模。
- **默认展示结构化补丁，源码 Diff 明确标注**：
  - 将 `viewMode` 的标签文案优化为：`变更清单 (推荐)`（`patches`）、`Vue3 源码对比`（`vue`）、`DDL 源码对比`（`sql`），默认选中 `patches`。

### 2.2 修改 `frontend/src/views/PdeStudioView.vue`
- `handleCreateSnapshot(customNote?: string)` 支持接收可选 `customNote` 参数（兼容原有无参调用），并在保存快照时自动按当前 `meta.version` 递增 patch 版本号（如 `1.5.0 -> 1.5.1`）作为新快照默认版本号。

## 3. 允许修改文件与红线
- **允许新增**：`backend/tests/test_003a_version_summary.py`
- **允许修改**：`frontend/src/components/VersionDiffModal.vue`、`frontend/src/views/PdeStudioView.vue`
- **严禁触碰**：`backend/src/`、历史测试、`frontend/src/App.vue`、`VersionDiffBody.vue`；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_003a_version_summary.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 检查 `VersionDiffModal.vue` 快捷标签 | 包含 `初稿`、`评审定稿`、`AI改前备份` 快捷标签及 `create-snapshot` 传参 |
| TC-02 | 检查 `VersionDiffModal.vue` 语义摘要与模式标签 | 左侧版本项展示字段/区块统计摘要，模式标签为 `变更清单 (推荐)` / `Vue3 源码对比` / `DDL 源码对比` |
| TC-03 | 检查 `PdeStudioView.vue` 自动版本号递增 | `handleCreateSnapshot` 支持接收 `customNote` 并递增版本号 |
