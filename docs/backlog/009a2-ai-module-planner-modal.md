---
depends_on: [009a1]
allowed_files:
- frontend/src/components/AiModulePlannerModal.vue
- frontend/src/views/PdeStudioView.vue
- backend/tests/test_009a2_ai_planner_ui.py
max_files: 3
---

# 009a2：项目级 AI 规划器前端确认弹窗与一键落库

- **状态**：InReview  
- **分支**：`feat/009a2-ai-module-planner-modal`  
- **优先级**：P2

## 1. 背景与目标

`009a1` 已提供 `POST /api/v1/pde/projects/{project_id}/ai-plan-module` SSE 规划接口。本单在工作台顶栏新增「✨ AI 建模块」入口与预览确认弹窗，允许用户勾选保留/剔除待生成的表结构、字典与页面后再批量落库并自动刷新工作台。

## 2. 精确改造契约

1. **新建 `frontend/src/components/AiModulePlannerModal.vue`**（`<= 200` 行）：  
   - `props`: `{ token: string; projectId: string; role: string }`  
   - `emits`: `(e: 'close'): void` 与 `(e: 'committed', payload: { firstPageId?: string }): void`  
   - 行为：  
     - 输入自然语言模块需求（提供示例提示词如“新建供应商准入模块：含台账列表、准入申请表、资质明细子表与分级审批流”）；  
     - 点击「开始规划」通过 `fetch` 消费 `POST /api/v1/pde/projects/${projectId}/ai-plan-module` 的 SSE 流，实时展示步骤列表；  
     - 收到 `result` 后分三栏展示待生成清单并支持复选框勾选（默认全选）：① SQL 表与关系、② 项目字典、③ 页面树（列表/表单/审批流）；  
     - 非 `readonly` 点击「确认落库」时，依次调用既有接口：  
       1. 若勾选了表：先 `GET .../models` 读取现有模型，增量合并勾选的 `tables` 与相关 `relations` 后 `PUT .../models`；  
       2. 对每个勾选的字典调用 `upsertProjectDict`；  
       3. 对每个勾选的页面调用 `savePdePage`；  
       4. 全部完成后 `emit('committed', { firstPageId })` 并关闭弹窗。  
2. **修改 `frontend/src/views/PdeStudioView.vue`**（薄接入）：  
   - 顶栏操作区（`role !== 'readonly'` 时）新增按钮「✨ AI 建模块」打开 `AiModulePlannerModal`；  
   - 监听 `@committed`：重新调用 `loadProjectPages(currentProjectId.value)` 刷新页面树与项目字典，若返回 `firstPageId` 则自动选中该页面。  
3. **新建 `backend/tests/test_009a2_ai_planner_ui.py`**（`<= 90` 行）：校验组件行数、SSE 消费与增量落库接线。

## 3. 严禁触碰的红线

- 落库 `models` 必须先读后合并，严禁直接覆盖清空项目里已有的其他 SQL 表。  
- 严禁修改 `backend/src/` 下任何业务文件。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/src/components/AiModulePlannerModal.vue` 存在且 `<= 200` 行，消费 `/ai-plan-module` SSE 并提供表/字典/页面三类勾选控制。  
- `TC-02`：落库逻辑先拉取已有 `/models` 再增量合并，且 `PdeStudioView.vue` 已挂载弹窗并处理 `@committed` 刷新。  
- `TC-03`：`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `009a2`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/009a2-ai-module-planner-modal.md`、`frontend/src/views/PdeStudioView.vue`，切出分支 `feat/009a2-ai-module-planner-modal`。  
2. 并发新建 `frontend/src/components/AiModulePlannerModal.vue`（严格 `<= 200` 行）、更新 `PdeStudioView.vue`，并新建 `backend/tests/test_009a2_ai_planner_ui.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。