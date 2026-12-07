---
depends_on: [fix-003]
allowed_files:
- backend/tests/test_009b1_ai_and_sync.py
- backend/tests/test_009b1_dict_model_rbac.py
max_files: 2
---

# 009b1：后端核心链路 Pytest 自动化单测补全（离线零依赖）

- **状态**：Approved  
- **分支**：`feat/009b1-backend-core-pytest-suite`  
- **优先级**：P1

## 1. 背景与目标

当前 `backend/tests/` 仅有少量冒烟测试，缺少针对 AI Schema 裁剪/兜底、`sync-to-local` 永不覆盖 `*.logic.ts` 铁律、项目字典与 SQL 表模型 CRUD 权限拦截的系统性自动化回归用例。本单补全离线可跑的后端核心单测集（无需真实数据库与外部 LLM Key）。

## 2. 精确改造契约

1. **新建 `backend/tests/test_009b1_ai_and_sync.py`**（`<= 180` 行）：  
   - 测试 `prune_schema_for_llm`：`admin`/`form` 裁剪 `workflow` 与 `screenView`、`screen` 裁剪 `blocks` 与 `workflow`、`flow` 裁剪 `blocks` 与 `screenView`，且 `mockData` 截断为最多 1 条；  
   - 测试 `PdeAiService.generate_ops` 无 Key 兜底：查询模式（“有哪些待确认字段？”）、新增按钮、Tab 批量替换字段（“把字段改为 A\\tB\\tC”不把“改为”当字段名）、新增搜索栏到最顶部、创建子页面；  
   - 测试 `POST /api/v1/pde/sync-to-local`（使用 `tmp_path` \+ `TestClient`）：  
     - 首次同步写入 `safeFiles` 与 `_logic_stubs/`；  
     - 再次同步时，修改后的本地 `*.logic.ts` **严格保留原内容不被覆盖**（`skippedLogicCount >= 1`），`*.generated.vue` 正常覆盖更新，且即使 `safeFiles` 误传 `.logic.ts` 路径也会被服务端跳过。  
2. **新建 `backend/tests/test_009b1_dict_model_rbac.py`**（`<= 160` 行）：  
   - 使用 `FastAPI` `dependency_overrides` 注入内存伪仓库，测试：  
     - `GET/PUT/DELETE /api/v1/pde/projects/{project_id}/dicts`：按 `project_id` 隔离、删除不存在返回 `404`、`readonly` 写操作返回 `403`；  
     - `GET/PUT /api/v1/pde/projects/{project_id}/models`：空项目返回空 `tables`/`relations`、保存后完整回读、`readonly` 调用 `PUT` 返回 `403`；  
     - 未携带 Bearer Token 调用上述接口返回 `401`。

## 3. 严禁触碰的红线

- 严禁修改 `backend/src/` 下任何业务源码与既有历史测试文件。  
- 所有用例必须在 `LLM_API_KEY=""` 且无外网、无本地 PG 连接的环境下 3 秒内稳定通过。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`test_009b1_ai_and_sync.py` 覆盖 Schema 裁剪、5 类 AI 兜底指令与 `sync-to-local` `.logic.ts` 防覆盖保护。  
- `TC-02`：`test_009b1_dict_model_rbac.py` 覆盖字典与表模型 `401`/`403`/`404`/正常读写全分支。  
- `TC-03`：`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `009b1`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/009b1-backend-core-pytest-suite.md`、`backend/src/services/pde_ai_service.py`、`backend/src/api/pde_dict.py`、`backend/src/api/pde_model.py`，切出分支 `feat/009b1-backend-core-pytest-suite`。  
2. 并发新建 `backend/tests/test_009b1_ai_and_sync.py`（`<= 180` 行）与 `backend/tests/test_009b1_dict_model_rbac.py`（`<= 160` 行）落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。