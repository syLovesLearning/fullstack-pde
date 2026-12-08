---
ticket: "010c"
depends_on: ["010b"]
allowed_files:
  - frontend/src/components/panels/PageMetaPanel.vue
  - frontend/src/components/SqlModelsSidebar.vue
  - frontend/src/composables/useAiPlanStream.ts
  - frontend/src/components/AiModulePlannerModal.vue
  - backend/tests/test_010c_ui_polish.py
max_files: 5
---
# 010c-ui-guides-uuid-guard-and-ai-timer

- **状态**：InReview
- **提出日期**：2026-12-08
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `010c-ui-guides-uuid-guard-and-ai-timer`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/010c-ui-guides-uuid-guard-and-ai-timer.md`、`frontend/src/components/panels/PageMetaPanel.vue`、`frontend/src/components/SqlModelsSidebar.vue`、`frontend/src/components/AiModulePlannerModal.vue`，并从 `main` 切出 `feat/010c-ui-guides-uuid-guard-and-ai-timer`。
2. 【第 2 轮并发改码 + 写考卷】严格按第 2~3 节契约修改上述前端文件、新增 `frontend/src/composables/useAiPlanStream.ts`（确保 `AiModulePlannerModal.vue` 与 `useAiPlanStream.ts` 均严格 `<= 200` 行），并新增 `backend/tests/test_010c_ui_polish.py` 覆盖 `TC-01 ~ TC-03`。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
1. 未绑定审批流时「⚡ 一键推导状态字典」直接隐藏，新用户不知道需要先建并绑定审批流页面。
2. 非 UUID 占位项目 ID（如 `proj_pde_demo`）请求 `/models` 会在控制台产生 HTTP 422 红字噪音。
3. 「✨ AI 建模块」SSE 流式生成耗时约 20s+，需要实时用时计时与「取消生成」中断能力。

## 2. 精确契约与修改指南

### 2.1 修改 `frontend/src/components/panels/PageMetaPanel.vue`
- 当 `schema.meta.pageKind !== 'flow'` 时，始终渲染 `⚡ 一键推导状态字典` 按钮（不再直接隐藏），并绑定 `:disabled="!schema.meta.boundWorkflowPageId"`。
- 当 `!schema.meta.boundWorkflowPageId` 时，在按钮下方显示一行小字引导提示（`.workflow-hint`）：`请先在页面树新建并绑定审批流页面，方可使用状态字典推导`。

### 2.2 修改 `frontend/src/components/SqlModelsSidebar.vue`
- 定义 `const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;`。
- 在请求 `GET/PUT /api/v1/pde/projects/${props.projectId}/models` 前校验 `if (!UUID_RE.test(props.projectId || ''))`，非 UUID 时直接跳过远端请求（`loadModels` 清空状态并返回），避免触发 HTTP 422。

### 2.3 新增 `frontend/src/composables/useAiPlanStream.ts` 并改造 `AiModulePlannerModal.vue`
- **`useAiPlanStream.ts`**（`<= 100` 行）：封装 SSE 规划状态（`planning`, `elapsedSec`, `error`, `steps`, `bundle`），使用 `AbortController` 支持 `cancelPlan()` 中断 `fetch`，并在规划期间每秒递增 `elapsedSec`（在结束/取消/卸载时清理 `setInterval`）。
- **`AiModulePlannerModal.vue`**（严守 `<= 200` 行）：复用 `useAiPlanStream`，在规划进度区显示 `已用时 {{ elapsedSec }}s` 与「取消生成」按钮（`@click="cancelPlan"`）。

## 3. 允许修改文件与红线
- **允许新增**：`frontend/src/composables/useAiPlanStream.ts`、`backend/tests/test_010c_ui_polish.py`
- **允许修改**：`frontend/src/components/panels/PageMetaPanel.vue`、`frontend/src/components/SqlModelsSidebar.vue`、`frontend/src/components/AiModulePlannerModal.vue`
- **严禁触碰**：`backend/src/`、历史测试、`frontend/src/views/PdeStudioView.vue`、`frontend/src/App.vue`；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_010c_ui_polish.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 检查 `PageMetaPanel.vue` 审批流引导 | 保留禁用态 `⚡ 一键推导状态字典` 按钮并展示绑定审批流引导提示 |
| TC-02 | 检查 `SqlModelsSidebar.vue` UUID 守卫 | 校验 `UUID_RE` 后再请求 `/models`，非 UUID 占位 ID 不发请求 |
| TC-03 | 检查 `useAiPlanStream.ts` 与 `AiModulePlannerModal.vue` | 使用 `AbortController` 与 `elapsedSec` 计时，弹窗渲染「取消生成」且两文件均 `<= 200` 行 |
