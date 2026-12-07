---
depends_on: [007a]
allowed_files:
- frontend/src/utils/workflowRunner.ts
- frontend/src/components/DemoWorkflowBar.vue
- frontend/src/components/DemoPreviewModal.vue
- frontend/src/views/PdeStudioView.vue
- backend/tests/test_007b_workflow_runner.py
max_files: 5
---

# 007b：DemoPreviewModal 审批流真运行（分流/通过/驳回/按钮显隐）

- **状态**：Approved  
- **分支**：`feat/007b-demo-workflow-runner`  
- **优先级**：P1

## 1. 背景与目标

`007a` 已打通业务页与 `FlowCanvas` 审批流绑定及状态字典推导。本单新增轻量前端流程执行器 `workflowRunner.ts` 与演示态审批栏 `DemoWorkflowBar.vue`，在 `DemoPreviewModal` 中真实运行条件分支（如 `gross_margin >= 0.15`）、多级审批、驳回重提与按钮状态显隐控制。

## 2. 精确改造契约

1. **新建 `frontend/src/utils/workflowRunner.ts`**（`<= 180` 行，禁止使用 `eval`）：  
   - 导出纯函数 `evaluateConditionExpr(expression: string, row: Record<string, any>): boolean`：安全解析简单比较表达式 `<field> (>=|<=|>|<|==|!=) <number|string>`（支持多条件 `&&` / `||`），按 `row[field]` 求值。  
   - 导出纯函数 `resolveNextApproval(workflow: PdeSchema['workflow'], fromNodeId: string, row: Record<string, any>): { status: string; nodeId: string; title: string }`：  
     - 从 `fromNodeId` 沿 `workflow.edges` 向下推进（最多 12 步防环）：  
       - 遇到 `condition` 节点：调用 `evaluateConditionExpr(node.config?.expression, row)`；为 `true` 时优先选标签含 `达标|是|通过|true` 或第一条出边，为 `false` 时优先选标签含 `低|否|不达标|特批|false` 或第二条出边；  
       - 遇到 `approval` 节点：停止并返回 `{ status: 'pending_' + node.id, nodeId: node.id, title: node.title }`；  
       - 遇到 `end` 节点或无后续出边：返回 `{ status: 'approved', nodeId: node.id, title: node.title || '审批归档' }`。  
   - 导出纯函数 `runWorkflowAction(workflow: PdeSchema['workflow'], action: 'submit' | 'approve' | 'reject', row: Record<string, any>, comment = ''): { nextStatus: string; nodeTitle: string; trace: string }`：  
     - `submit`：从 `start` 节点调用 `resolveNextApproval`；  
     - `approve`：从当前 `row.status` 对应的 `pending_<nodeId>` 解析出 `nodeId`，再调用 `resolveNextApproval`；  
     - `reject`：退回 `draft`（起草态，允许修改后重新提交），`trace` 记录驳回意见。  
   - 导出纯函数 `isButtonVisibleByStatus(btn: ActionButtonItem, currentStatus: string): boolean`：若 `btn.visibleWhenStatus?.length` 为空返回 `true`，否则判断 `btn.visibleWhenStatus.includes(currentStatus)`。  
2. **新建 `frontend/src/components/DemoWorkflowBar.vue`**（`<= 180` 行）：  
   - `props`: `{ workflow: PdeSchema['workflow']; currentStatus: string; role: string; row: Record<string, any> }`  
   - `emits`: `(e: 'action', payload: { action: 'submit' | 'approve' | 'reject'; comment: string }): void`  
   - 行为：顶部展示横向审批节点步骤条（高亮当前 `pending_<nodeId>` 节点）；右侧展示审批意见输入框与动作按钮：  
     - 当 `currentStatus` 为空、`'draft'` 或 `'rejected'` 时，展示「提交审批」；  
     - 当 `currentStatus` 为 `'pending_<nodeId>'` 时，仅当 `role === 'admin'` 或 `role === activeNode.config?.role` 时展示「✓ 审批通过」与「✕ 驳回重提」，否则显示「等待 \${activeNode.config?.role \|\| '指定角色'} 审批」。  
3. **修改 `frontend/src/components/DemoPreviewModal.vue` & `PdeStudioView.vue`**（薄接入）：  
   - `PdeStudioView.vue` 向 `DemoPreviewModal` 传入 `:role="role"`；  
   - `DemoPreviewModal.vue` 新增可选 prop `role?: string`（默认 `'admin'`）；根据 `activePage.meta.boundWorkflowPageId` 在 `allPages` 中查找绑定的 `flow` 页面；存在绑定流程时在主画布顶部渲染 `<DemoWorkflowBar>`；触发 `@action` 时调用 `runWorkflowAction`，实时更新当前选中行与 `formState.status`，并将审批轨迹写入 `apiLogs` 与 Toast；`ButtonBar` 与 `DataTable` 的 `rowActions` 通过 `isButtonVisibleByStatus` 控制按钮显隐。  
4. **新建 `backend/tests/test_007b_workflow_runner.py`**（`<= 100` 行）：校验 `workflowRunner.ts` 与 `DemoWorkflowBar.vue` 行数、无 `eval` 约束及接线。

## 3. 严禁触碰的红线

- 严禁在 `workflowRunner.ts` 中使用 `eval` 或 `new Function`。  
- 严禁修改 `frontend/src/components/FlowCanvas.vue` 与 `backend/src/` 下任何业务文件。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/src/utils/workflowRunner.ts` 与 `frontend/src/components/DemoWorkflowBar.vue` 均存在且 `<= 200` 行，`workflowRunner.ts` 不包含 `eval(` 或 `new Function`。  
- `TC-02`：`workflowRunner.ts` 导出 `evaluateConditionExpr`、`resolveNextApproval`、`runWorkflowAction`、`isButtonVisibleByStatus`；支持 `submit` 分流、`approve` 推进与 `reject` 退回 `draft`。  
- `TC-03`：`DemoPreviewModal.vue` 已挂载 `DemoWorkflowBar` 并接入 `isButtonVisibleByStatus`；`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `007b`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/007b-demo-workflow-runner.md`、`frontend/src/views/PdeStudioView.vue`，切出分支 `feat/007b-demo-workflow-runner`。  
2. 并发新建 `frontend/src/utils/workflowRunner.ts`（`<= 180` 行）与 `frontend/src/components/DemoWorkflowBar.vue`（`<= 180` 行），对 `DemoPreviewModal.vue` 与 `PdeStudioView.vue` 做薄接入，并新建 `backend/tests/test_007b_workflow_runner.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。