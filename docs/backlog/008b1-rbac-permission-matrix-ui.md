---
depends_on: [005b1]
allowed_files:
- frontend/src/types/pde.ts
- frontend/src/components/PermissionMatrixModal.vue
- frontend/src/components/DemoPreviewModal.vue
- frontend/src/views/PdeStudioView.vue
- backend/tests/test_008b1_permission_matrix.py
max_files: 5
---

# 008b1：页面/字段/按钮级 RBAC 权限矩阵建模与演示态预览

- **状态**：Approved  
- **分支**：`feat/008b1-rbac-permission-matrix-ui`  
- **优先级**：P2

## 1. 背景与目标

系统已有 `admin` / `user` / `readonly` 角色与 `groups` 分组，但尚未下沉到原型页面的字段可见性、只读控制与按钮权限点建模。本单扩展 Schema 权限结构、提供可视化权限矩阵配置弹窗，并在 `DemoPreviewModal` 中支持按角色/分组实时预览权限裁剪效果。

## 2. 精确改造契约

1. **`frontend/src/types/pde.ts`**：  
   - 新增类型：  
     - `export interface FieldPermissionSpec { readGroups?: string[]; writeGroups?: string[] }`  
     - `export interface ButtonPermissionSpec { allowRoles?: string[]; allowGroups?: string[]; permissionCode?: string }`  
   - 在 `PdeSchema['meta']` 新增 `permissions?: { allowRoles?: string[]; allowGroups?: string[] };`；  
   - 在 `EntityField` 新增 `permissions?: FieldPermissionSpec;`；  
   - 在 `ActionButtonItem` 新增 `permissions?: ButtonPermissionSpec;`。  
2. **新建 `frontend/src/components/PermissionMatrixModal.vue`**（`<= 200` 行）：  
   - `props`: `{ page: PdeSchema; role: string }`  
   - `emits`: `(e: 'close'): void`  
   - 行为：内置标准分组列表 `['public', 'engineering', 'product', 'finance']` 与角色列表 `['admin', 'user', 'readonly']`；提供两个 Tab：  
     - **字段权限矩阵**：表格列出所有 `EntityField`，每行按分组勾选「可看 (`readGroups`) / 可改 (`writeGroups`)」（全不勾表示不限制，保持向后兼容）；  
     - **按钮权限矩阵**：表格列出所有 `ButtonBar` 按钮与 `DataTable` `rowActions`，支持配置 `allowRoles` 多选与 `permissionCode`（如 `order:approve`）。  
3. **修改 `frontend/src/components/DemoPreviewModal.vue` & `PdeStudioView.vue`**（薄接入）：  
   - `PdeStudioView.vue` 顶栏新增「🔐 权限矩阵」按钮打开 `PermissionMatrixModal`；  
   - `DemoPreviewModal.vue` 顶部增加「预览分组」切换下拉（`public` / `engineering` / `product` / `finance`）与「预览角色」切换（`admin` / `user` / `readonly`）；  
   - 新增辅助判断：`canReadField(field)`（`admin` 默认全放行，否则若 `readGroups?.length` 存在则须命中当前预览分组）、`canWriteField(field)`（`readonly` 禁写；若 `writeGroups?.length` 存在则须命中）、`canSeeButton(btn)`（若 `allowRoles?.length` 存在须命中预览角色）；  
   - 表单与表格列按 `canReadField` 隐藏敏感字段，输入框按 `!canWriteField` 置只读，按钮按 `canSeeButton` 隐藏。  
4. **新建 `backend/tests/test_008b1_permission_matrix.py`**（`<= 100` 行）：校验类型定义、组件行数与演示态权限裁剪接线。

## 3. 严禁触碰的红线

- 严禁修改 `frontend/src/utils/frontendExporter.ts`、`frontend/src/utils/backendExporter.ts`（双端代码生成留到 `008b2`）。  
- 严禁破坏未配置 `permissions` 字段的历史页面（默认全部可见可写）。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`types/pde.ts` 导出了 `FieldPermissionSpec`、`ButtonPermissionSpec`，并在 `PdeSchema['meta']`、`EntityField`、`ActionButtonItem` 中挂载可选 `permissions`。  
- `TC-02`：`frontend/src/components/PermissionMatrixModal.vue` 存在且 `<= 200` 行；`DemoPreviewModal.vue` 支持预览分组/角色切换并实现 `canReadField`/`canWriteField`/`canSeeButton` 裁剪。  
- `TC-03`：`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `008b1`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/008b1-rbac-permission-matrix-ui.md`、`frontend/src/types/pde.ts`，切出分支 `feat/008b1-rbac-permission-matrix-ui`。  
2. 并发新建 `frontend/src/components/PermissionMatrixModal.vue`（严格 `<= 200` 行），更新 `types/pde.ts`、`DemoPreviewModal.vue`、`PdeStudioView.vue`，并新建 `backend/tests/test_008b1_permission_matrix.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。