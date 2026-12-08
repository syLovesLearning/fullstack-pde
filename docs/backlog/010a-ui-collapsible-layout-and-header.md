---
ticket: "010a"
depends_on: []
allowed_files:
  - frontend/src/App.vue
  - frontend/src/views/PdeStudioView.vue
  - backend/tests/test_010a_ui_layout.py
max_files: 3
---
# 010a-ui-collapsible-layout-and-header

- **状态**：Approved
- **提出日期**：2026-12-08
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `010a-ui-collapsible-layout-and-header`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/010a-ui-collapsible-layout-and-header.md`、`frontend/src/App.vue`、`frontend/src/views/PdeStudioView.vue`，并从 `main` 切出 `feat/010a-ui-collapsible-layout-and-header`。
2. 【第 2 轮并发改码 + 写考卷】严格按第 2~3 节契约修改 `App.vue`、`PdeStudioView.vue`，并新增 `backend/tests/test_010a_ui_layout.py` 覆盖 `TC-01 ~ TC-03`（`App.vue` 与 `PdeStudioView.vue` 为存量豁免文件，改动保持精简勿大幅堆砌）。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
解决桌面中等宽度下四栏并列（外层黑底导航 + 内层页面树 + 中间画布 + 右侧属性栏）导致顶栏被遮挡、画布被挤压、整页出现横向滚动条，以及已登录状态下顶栏仍高权重展示蓝色「登录/注册」按钮的问题。

## 2. 精确契约与修改指南

### 2.1 修改 `frontend/src/App.vue`
- **外层导航可收起**：
  - 新增 `const sidebarCollapsed = ref(false);`。
  - 在 `.sidebar` 顶部品牌区增加折叠按钮（`class="sidebar-collapse-btn"`、`title="收起/展开导航"`、`@click="sidebarCollapsed = !sidebarCollapsed"`），显示 `sidebarCollapsed ? '▶' : '◀'`。
  - `.sidebar` 动态绑定 `:class="{ collapsed: sidebarCollapsed }"`；`.sidebar.collapsed` 宽度收窄为 `64px`，隐藏分组标题与菜单文字，仅保留图标且菜单项带 `:title="item.title"`。
- **已登录 Header 精简**：
  - 在外层 `.topbar` 用户操作区中，仅当 `!currentUser` 时显示蓝色主按钮「登录/注册」；当 `currentUser` 存在时显示紧凑次级按钮「切换账号」与「退出」，避免已登录仍误导用户。

### 2.2 修改 `frontend/src/views/PdeStudioView.vue`
- **工作台左侧面板可折叠**：
  - 新增 `const leftSidebarCollapsed = ref(false);`。
  - 在 `.studio-topbar .left-info` 左侧增加折叠按钮（`class="sidebar-toggle-btn"`、`@click.stop="leftSidebarCollapsed = !leftSidebarCollapsed"`），文案为 `leftSidebarCollapsed ? '» 页面树' : '« 收起'`。
  - `<PageMenuSidebar v-show="!leftSidebarCollapsed" ... />`。
- **防止横向溢出**：
  - 确保 `.main-area` 与 `.canvas-col` 样式均包含 `min-width: 0;`，`.studio-topbar` 支持合理换行或弹性收缩而不撑破视口。

## 3. 允许修改文件与红线
- **允许新增**：`backend/tests/test_010a_ui_layout.py`
- **允许修改**：`frontend/src/App.vue`、`frontend/src/views/PdeStudioView.vue`
- **严禁触碰**：`backend/src/`、历史测试；严禁启动本地开发服务器；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_010a_ui_layout.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 检查 `App.vue` 外层导航折叠 | 定义 `sidebarCollapsed`、`.sidebar.collapsed` 样式与折叠按钮 |
| TC-02 | 检查 `App.vue` 已登录 Header | 「登录/注册」按钮受 `!currentUser` 条件控制，已登录时不显示主登录按钮 |
| TC-03 | 检查 `PdeStudioView.vue` 内层面板折叠与溢出防护 | 定义 `leftSidebarCollapsed` 控制 `PageMenuSidebar` 显隐，且 `.main-area` / `.canvas-col` 含 `min-width: 0` |
