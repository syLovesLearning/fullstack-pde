---
depends_on: [009b2]
allowed_files:
- frontend/src/components/demo/DemoMockDrawer.vue
- frontend/src/components/demo/DemoSubpageModal.vue
- frontend/src/components/demo/DemoBlockStage.vue
- frontend/src/components/DemoPreviewModal.vue
- scripts/verify.py
- backend/tests/test_009c2_demo_modal_split.py
max_files: 6
---

# 009c2：存量超大文件拆解（二）— DemoPreviewModal.vue 抽离为 3 个子组件

- **状态**：Approved  
- **分支**：`feat/009c2-refactor-demo-modal-split`  
- **优先级**：P2

## 1. 背景与目标

`frontend/src/components/DemoPreviewModal.vue` 是全仓最重的 Vue 组件（超 1100 行），把主舞台渲染、右侧 Mock/接口日志抽屉与多层子页面弹窗全部耦合在一个文件内。本单将其拆分为 3 个独立子组件 \+ 精简协调壳，将所有相关文件压至 `<= 200` 行并移出 `LEGACY_LINE_EXEMPT`。

## 2. 精确改造契约

1. **新建 `frontend/src/components/demo/DemoMockDrawer.vue`**（`<= 195` 行）：承接右侧「接口模拟 / Mock 数据 JSON 编辑 / 调用日志」三 Tab 抽屉 UI 与事件（`test-endpoint`、`regenerate-mock`、`apply-mock-json`、`clear-logs`）。  
2. **新建 `frontend/src/components/demo/DemoSubpageModal.vue`**（`<= 195` 行）：承接多层子页面弹窗栈顶部弹窗的头部模式切换（`create`/`edit`/`view`）、区块渲染（复用 `DemoBlockStage`）与保存/关闭事件。  
3. **新建 `frontend/src/components/demo/DemoBlockStage.vue`**（`<= 200` 行）：承接通用区块渲染（`TabGroup`、`ButtonBar`、`FilterBar`、`DataTable`、`FormSection`、`StatCards`、`StepFlow`、`DetailCard` 及已接入的 `EditableSubTable`/`relation_picker`），同时服务主舞台与子页面弹窗，消除原文件中双份重复模板代码。  
4. **重构 `frontend/src/components/DemoPreviewModal.vue`**（`<= 200` 行）：仅保留顶栏、页面栈/弹窗栈状态机、Runtime Context 组装与子组件编排，对外 `props` 与 `emits` 保持 100% 不变。  
5. **更新 `scripts/verify.py`**：从 `LEGACY_LINE_EXEMPT` 中删除 `"frontend/src/components/DemoPreviewModal.vue"`。  
6. **新建 `backend/tests/test_009c2_demo_modal_split.py`**（`<= 80` 行）：断言 4 个 Vue 文件均 `<= 200` 行且豁免已移除。

## 3. 严禁触碰的红线

- 纯结构重构，严禁改变 `DemoPreviewModal.vue` 对 `PdeStudioView.vue` 的 `props` / `emits` 契约，严禁删减既有演示态功能。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`DemoMockDrawer.vue`、`DemoSubpageModal.vue`、`DemoBlockStage.vue`、`DemoPreviewModal.vue` 行数均严格 `<= 200` 行。  
- `TC-02`：`scripts/verify.py` 的 `LEGACY_LINE_EXEMPT` 不再包含 `"frontend/src/components/DemoPreviewModal.vue"`。  
- `TC-03`：`python scripts/verify.py`（含 `TYPE_CHECK`、`FRONTEND_BUILD`、`FRONTEND_TEST`、`LINE_LIMIT`）全绿通过。

严格按 `AGENTS.md` 执行 `009c2`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/009c2-refactor-demo-modal-split.md`、`frontend/src/components/DemoPreviewModal.vue`、`scripts/verify.py`，切出分支 `feat/009c2-refactor-demo-modal-split`。  
2. 并发新建 `frontend/src/components/demo/{DemoMockDrawer,DemoSubpageModal,DemoBlockStage}.vue` 并精简 `DemoPreviewModal.vue`（4 个文件均严格 `<= 200` 行），更新 `scripts/verify.py` 移除豁免，并新建 `backend/tests/test_009c2_demo_modal_split.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。