---
depends_on: [008b1]
allowed_files:
- frontend/src/utils/permissionExporter.ts
- frontend/src/utils/frontendExporter.ts
- frontend/src/utils/backendExporter.ts
- backend/tests/test_008b2_rbac_codegen.py
max_files: 4
---

# 008b2：RBAC 权限矩阵双端代码生成（Vue3 权限守卫 \+ FastAPI 路由/字段裁剪）

- **状态**：InReview  
- **分支**：`feat/008b2-rbac-dual-codegen-export`  
- **优先级**：P2

## 1. 背景与目标

`008b1` 已实现页面/字段/按钮级权限矩阵建模与演示态预览。本单新建独立导出模块 `permissionExporter.ts`（`<= 190` 行），将 RBAC 权限守卫同时穿透到导出的 Vue3 前端代码与 FastAPI 后端代码，避免敏感字段（如毛利率、底价）与高危按钮仅靠前端隐藏。

## 2. 精确改造契约

1. **新建 `frontend/src/utils/permissionExporter.ts`**（`<= 190` 行）：  
   - 导出纯函数 `generateFrontendPermissionRuntime(): string`：生成 `src/pde-runtime/permission.ts`，读取本地登录用户（`localStorage.getItem('user_info')` 中的 `role` / `groups`），导出 `canReadField(fieldPerm)`、`canWriteField(fieldPerm)`、`canUseButton(btnPerm)`（`admin` 全放行，未配置权限默认放行）。  
   - 导出纯函数 `buildButtonPermissionAttr(btn: ActionButtonItem): string`：若按钮配置了 `permissions`（`allowRoles`/`allowGroups`/`permissionCode`），返回  `v-if="canUseButton(...)"` 属性片段，否则返回空字符串。  
   - 导出纯函数 `buildBackendPermissionHelperPy(page: PdeSchema): string`：生成 Python 片段，包含：  
     - `FIELD_READ_GROUPS: dict[str, list[str]]`（仅收录配置了 `readGroups` 的敏感字段）；  
     - `_filter_sensitive_fields(row: dict[str, Any], role: str, groups: list[str]) -> dict[str, Any]`（非 `admin` 且分组未命中 `readGroups` 时移除该字段，防止后端响应泄露）；  
     - `_require_page_access(request: Request)` 轻量依赖函数（读取 `X-User-Role` / `X-User-Groups` 请求头，若页面配置了 `meta.permissions.allowRoles` 且不命中返回 `403`）。  
2. **修改 `frontend/src/utils/frontendExporter.ts`**（薄接入）：  
   - `generateCoreRuntimeFiles` 写入 `'src/pde-runtime/permission.ts': generateFrontendPermissionRuntime()`；  
   - `renderBlockVue` 对按钮拼接 `buildButtonPermissionAttr(btn)`，对配置了 `permissions` 的表格列加 `v-if="canReadField(...)"`；  
   - `usePdePage.ts` 的 `isVisible` / `isReadonly` 模板内接入 `canReadField(f.permissions)` 与 `!canWriteField(f.permissions)`。  
3. **修改 `frontend/src/utils/backendExporter.ts`**（薄接入）：  
   - 在生成的 `{slug}_controller.py` 中，仅当页面或字段存在 `permissions` 配置时注入 `buildBackendPermissionHelperPy(page)`，并在 `list` / `detail` 返回前调用 `_filter_sensitive_fields` 裁剪敏感字段；无权限配置时输出与原版完全兼容。  
4. **新建 `backend/tests/test_008b2_rbac_codegen.py`**（`<= 100` 行）：校验 `permissionExporter.ts` 行数、导出符号及双端接线。

## 3. 严禁触碰的红线

- 严禁在生成的后端代码中引入 ORM 或外部鉴权第三方包。  
- 严禁破坏无 `permissions` 配置页面的既有生成输出。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/src/utils/permissionExporter.ts` 存在且 `<= 200` 行，导出 `generateFrontendPermissionRuntime`、`buildButtonPermissionAttr`、`buildBackendPermissionHelperPy`。  
- `TC-02`：`frontendExporter.ts` 输出 `src/pde-runtime/permission.ts` 并接入 `canUseButton`/`canReadField`；`backendExporter.ts` 在存在字段权限时注入 `_filter_sensitive_fields` 响应裁剪。  
- `TC-03`：`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `008b2`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/008b2-rbac-dual-codegen-export.md`，切出分支 `feat/008b2-rbac-dual-codegen-export`。  
2. 并发新建 `frontend/src/utils/permissionExporter.ts`（`<= 190` 行），对 `frontendExporter.ts` 与 `backendExporter.ts` 做薄接入，并新建 `backend/tests/test_008b2_rbac_codegen.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。