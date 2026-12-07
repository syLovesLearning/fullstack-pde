---
depends_on: [005b1]
allowed_files:
- frontend/src/types/pde.ts
- frontend/src/utils/workflowStatusSync.ts
- frontend/src/components/panels/PageMetaPanel.vue
- frontend/src/components/panels/BlockConfigPanel.vue
- frontend/src/views/PdeStudioView.vue
- backend/tests/test_007a_workflow_binding.py
max_files: 6
---

# 007a：业务页面与 FlowCanvas 审批流绑定及状态枚举自动推导

- **状态**：InReview  
- **分支**：feat/007a-workflow-binding-and-status-dict  
- **优先级**：P1

## 1. 背景与目标

当前 FlowCanvas 绘制的审批流与业务单据页、状态字段相互孤立。本单支持将 admin / form 页面绑定到同项目内的 flow 审批流页面，一键从审批节点推导标准状态枚举写入项目字典（pde_project_dicts），并在按钮属性面板支持按状态控制可见性（visibleWhenStatus）。

## 2. 精确改造契约

1. **frontend/src/types/pde.ts**：  
   - PdeSchema['meta'] 新增可选字段 boundWorkflowPageId?: string;；  
   - ActionButtonItem 新增可选字段 visibleWhenStatus?: string[];。  
2. **新建 frontend/src/utils/workflowStatusSync.ts**（<= 160 行）：  
   - 导出纯函数 deriveWorkflowStatusOptions(workflow: PdeSchema['workflow'], existingOptions?: ProjectDictOption[]): ProjectDictOption[]：  
     - 固定首项 { value: 'draft', label: '草稿', color: 'gray' }；  
     - 遍历 workflow.nodes 中 type \=== 'approval' 的节点，逐个生成 { value: 'pending_' \+ node.id, label: '待' \+ node.title, color: 'amber' }；  
     - 固定末两项 { value: 'approved', label: '已通过', color: 'green' } 与 { value: 'rejected', label: '已驳回', color: 'red' }；  
     - 若 existingOptions 中已存在同 value 项，保留其原有 color 实现增量同步不丢色。  
   - 导出纯函数 buildWorkflowDictCode(pageId: string): string：返回 wf_status_\${pageId.replace(/^page_/, '').replace(/[^a-zA-Z0-9_]/g, '_')}。  
3. **修改 frontend/src/components/panels/PageMetaPanel.vue**：  
   - 当 schema.meta.pageKind \!== 'flow' 时，增加「绑定审批流」<select>（列出 pages 中所有 pageKind \=== 'flow' 的页面），读写 schema.meta.boundWorkflowPageId；  
   - 已绑定审批流且非只读时，展示按钮「⚡ 一键推导状态字典」，点击 emit('sync-workflow-status')。  
4. **修改 frontend/src/components/panels/BlockConfigPanel.vue**：  
   - 在 ButtonBar 按钮卡片与 DataTable 的 rowActions 卡片中，新增「可见状态 (visibleWhenStatus)」输入框（逗号分隔状态 value，如 draft,rejected，留空表示所有状态均可见），双向同步到 btn.visibleWhenStatus。  
5. **修改 frontend/src/views/PdeStudioView.vue**（薄接入）：  
   - 监听 PageMetaPanel 的 @sync-workflow-status：查找绑定的 flow 页面，调用 deriveWorkflowStatusOptions 与 upsertProjectDict 写入后端 pde_project_dicts，刷新 projectDicts，并自动将当前页 status 字段（若存在）的 dictCode 指向该字典编码，弹出成功提示。  
6. **新建 backend/tests/test_007a_workflow_binding.py**（<= 100 行）：校验 workflowStatusSync.ts 行数、导出及接线。

## 3. 严禁触碰的红线

- 严禁修改 frontend/src/components/FlowCanvas.vue 与 backend/src/ 下任何业务文件。

## 4. 验收考卷（必须落为 pytest）

- TC-01：types/pde.ts 包含 boundWorkflowPageId?: string 与 visibleWhenStatus?: string[]。  
- TC-02：frontend/src/utils/workflowStatusSync.ts 存在且 <= 200 行，导出 deriveWorkflowStatusOptions（含 draft/pending_/approved/rejected 及增量保色逻辑）与 buildWorkflowDictCode。  
- TC-03：PageMetaPanel.vue、BlockConfigPanel.vue、PdeStudioView.vue 已完成接入；python scripts/verify.py 全绿通过。

严格按 AGENTS.md 执行 007a（禁止调用 TodoWrite 与单独探测类 Bash，读/写尽量并发）：

1. 并发读取 AGENTS.md、docs/CODE_INDEX.md、docs/PITFALLS.md、docs/backlog/007a-workflow-binding-and-status-dict.md、frontend/src/types/pde.ts、frontend/src/components/panels/PageMetaPanel.vue、frontend/src/components/panels/BlockConfigPanel.vue，切出分支 feat/007a-workflow-binding-and-status-dict。  
2. 并发新建 frontend/src/utils/workflowStatusSync.ts（<= 160 行），更新 types/pde.ts、PageMetaPanel.vue、BlockConfigPanel.vue、PdeStudioView.vue，并新建 backend/tests/test_007a_workflow_binding.py 落实 TC-01 \~ TC-03。  
3. 直接运行 python scripts/verify.py；同一报错最多自修 2 轮，第 2 轮仍失败立即写 STATUS: ESCALATE_TO_LARGE_MODEL。  
4. 写入 .agent-bus/execution_report.md（顶部仅含 STATUS: PASS、FAILED_GATES: []、CHANGED_FILES: [...]），运行 python pack_review.py，最后将本任务单状态改为 InReview 并运行 python scripts/poll_task.py --unlock（严禁 git push 或合并 main）。