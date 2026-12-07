---
depends_on: []
allowed_files:
- docs/API_SPEC.md
- docs/ARCHITECTURE.md
- docs/PRD.md
- frontend/src/utils/frontendExporter.ts
- frontend/src/views/PdeStudioView.vue
- backend/tests/test_api_spec_sync.py
max_files: 6
---

# fix-003：全仓 vue-tsc 类型清零与契约文档对齐

- **状态**：Approved  
- **分支**：`fix/fix-003-typecheck-and-docs-sync`  
- **优先级**：P0

## 1. 背景与目标

当前 `main` 已合入 `004c-generate-form-from-relations`，但 `docs/API_SPEC.md` 缺少识图建页、Zip 导出、本地同步、项目字典（`002c`）与 SQL 表模型（`004a`）接口，`ai-modify` 仍写旧版 `patch_js`；`docs/ARCHITECTURE.md` 与 `docs/PRD.md` 也落后于实际源码。本单完成全仓 `vue-tsc` 零报错核验、核心文档对齐与接口防漂移单测。

## 2. 精确改造契约

1. **前端类型核验**：运行 `pnpm --dir frontend type-check`（`vue-tsc --noEmit`）；若仍有报错，仅在 `frontendExporter.ts` / `PdeStudioView.vue` 内最小修复至 0 error。  
2. **更新 `docs/API_SPEC.md`**：  
   - 将 `POST /api/v1/pde/projects/{project_id}/pages/{page_id}/ai-modify` 响应契约修正为 `{mode, summary, ops, source}`（删除 `patch_js` 及 Web Worker 旧描述）；  
   - 补全以下全部已上线接口（方法、路径、鉴权、请求体/响应摘要）：  
     - `POST /api/v1/pde/projects/{project_id}/pages/from-image`  
     - `POST /api/v1/pde/projects/{project_id}/pages/from-image-stream`  
     - `POST /api/v1/pde/export-frontend-zip`  
     - `POST /api/v1/pde/sync-to-local`  
     - `GET /api/v1/pde/projects/{project_id}/dicts`  
     - `PUT /api/v1/pde/projects/{project_id}/dicts/{dict_code}`  
     - `DELETE /api/v1/pde/projects/{project_id}/dicts/{dict_code}`  
     - `GET /api/v1/pde/projects/{project_id}/models`  
     - `PUT /api/v1/pde/projects/{project_id}/models`  
3. **更新 `docs/ARCHITECTURE.md` 与 `docs/PRD.md`**：  
   - `ARCHITECTURE.md` 补全 `pde_dict.py`、`pde_model.py`、`pde_ai_service.py`、`VisionImportView.vue`、`SqlFieldImportView.vue`、`SqlModelsSidebar.vue`、`DemoPreviewModal.vue`、`CodegenPreviewModal.vue`、`VersionDiffModal.vue`、`sqlDdlParser.ts`、`relationFormGenerator.ts`；  
   - `PRD.md` 第 4、5 节同步更新为当前真实状态（补齐 `002a~004c` 已完成能力，清理已修复的 TS 报错项）。  
4. **新增 `backend/tests/test_api_spec_sync.py`**（`<= 120` 行）：导入 `src.main.app`，提取所有 `/api/v1/` 路由并与 `docs/API_SPEC.md` 核对。

## 3. 严禁触碰的红线

- 严禁修改 `backend/src/` 下任何业务源码与数据库迁移脚本。  
- 严禁修改 `scripts/verify.py` 及已有历史测试文件。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`src.main.app` 中所有 `/api/v1/` 路由路径（规范化参数名后）均在 `docs/API_SPEC.md` 中出现。  
- `TC-02`：`docs/API_SPEC.md` 中不包含已废弃字段 `patch_js`，且包含 `ops`、`dicts`、`models`、`from-image-stream`、`export-frontend-zip`、`sync-to-local`。  
- `TC-03`：`python scripts/verify.py`（含 `PYTEST` / `TYPE_CHECK` / `FRONTEND_BUILD` / `LINE_LIMIT` / `CODE_INDEX`）全部通过。

严格按 `AGENTS.md` 执行 `fix-003`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/fix-003-typecheck-and-docs-sync.md`、`docs/API_SPEC.md`、`docs/ARCHITECTURE.md`、`docs/PRD.md`，从当前基线切出分支 `fix/fix-003-typecheck-and-docs-sync`。  
2. 并发更新 `docs/API_SPEC.md`、`docs/ARCHITECTURE.md`、`docs/PRD.md`，并新建 `backend/tests/test_api_spec_sync.py` 落实 `TC-01 ~ TC-02`（确保 `<= 200` 行）。  
3. 直接运行 `python scripts/verify.py`；若 `TYPE_CHECK` 报错仅在允许文件内最小修复，同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。