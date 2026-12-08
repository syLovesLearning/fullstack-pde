---
ticket: "010b"
depends_on: ["010a"]
allowed_files:
  - frontend/src/components/StudioErrorBoundary.vue
  - frontend/src/views/PdeStudioView.vue
  - backend/tests/test_010b_topbar_and_boundary.py
max_files: 3
---
# 010b-studio-topbar-grouping-and-error-boundary

- **状态**：Approved
- **提出日期**：2026-12-08
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `010b-studio-topbar-grouping-and-error-boundary`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/010b-studio-topbar-grouping-and-error-boundary.md`、`frontend/src/views/PdeStudioView.vue`，并从 `main` 切出 `feat/010b-studio-topbar-grouping-and-error-boundary`。
2. 【第 2 轮并发改码 + 写考卷】新增 `frontend/src/components/StudioErrorBoundary.vue`（严格 `<= 80` 行），修改 `PdeStudioView.vue`，并新增 `backend/tests/test_010b_topbar_and_boundary.py` 覆盖 `TC-01 ~ TC-03`。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
1. 工作台顶栏平级按钮过多（近 10 个），高频设计操作与低频工程工具混杂，窄屏下易被裁切。
2. 弹窗或局部预览组件异常时会拖垮整个 Studio 画布树，需要 Vue 错误边界隔离。

## 2. 精确契约与修改指南

### 2.1 新增 `frontend/src/components/StudioErrorBoundary.vue`（严格 `<= 80` 行）
- 使用 Vue `onErrorCaptured` 捕获子组件异常，记录 `errMsg = ref('')`，并返回 `false` 阻止异常继续向上冒泡。
- 提供 `resetError()` 清空 `errMsg` 并触发重渲染。
- 模板中：无错时渲染 `<slot v-if="!errMsg" />`；出错时渲染隔离卡片 `.err-boundary-card`（展示错误摘要 + 「重试」按钮 `@click="resetError"`）。

### 2.2 修改 `frontend/src/views/PdeStudioView.vue`
- **错误边界隔离**：引入 `StudioErrorBoundary`，将 `DemoPreviewModal`、`CodegenPreviewModal`、`VersionDiffModal`、`ReverseSyncModal`、`PermissionMatrixModal`、`AiModulePlannerModal` 弹窗组包裹在 `<StudioErrorBoundary>` 内。
- **顶栏工具分组收口**：
  - 新增 `const showToolsMenu = ref(false);`，并在外层点击事件中与 `showBlockPicker = false` 一并关闭。
  - `.actions` 中保留核心主链路按钮外露：`+ 新增区块 ▾`、`✨ AI 建模块`、`✓ 确认 AI 改动`（条件显示）、`保存页面`、`▶ 演示 / Mock`、`⚡ 生成 Vue3 代码`。
  - 将低频工程/治理按钮（`🔐 权限矩阵`、`⇄ 反向同步`、`🕒 版本 / Diff (...)`、`导出 HTML`）折叠进「工程工具 ▾」下拉菜单（`.tools-dropdown-wrap`）。

## 3. 允许修改文件与红线
- **允许新增**：`frontend/src/components/StudioErrorBoundary.vue`、`backend/tests/test_010b_topbar_and_boundary.py`
- **允许修改**：`frontend/src/views/PdeStudioView.vue`
- **严禁触碰**：`backend/src/`、历史测试、`frontend/src/App.vue`；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_010b_topbar_and_boundary.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 检查 `StudioErrorBoundary.vue` | 文件存在且 `<= 200` 行，使用 `onErrorCaptured` 返回 `false` 并含「重试」按钮 |
| TC-02 | 检查 `PdeStudioView.vue` 异常隔离 | 使用 `<StudioErrorBoundary>` 包裹弹窗组件 |
| TC-03 | 检查 `PdeStudioView.vue` 顶栏分组 | 定义 `showToolsMenu` 并将 `权限矩阵`、`反向同步`、`版本 / Diff`、`导出 HTML` 收口至「工程工具 ▾」 |
