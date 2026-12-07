---
depends_on: [005a, 007a]
allowed_files:
- backend/src/schemas/pde_planner.py
- backend/src/services/pde_planner_service.py
- backend/src/api/pde_planner.py
- backend/src/api/**init**.py
- docs/API_SPEC.md
- backend/tests/test_009a1_ai_planner_api.py
max_files: 6
---

# 009a1：项目级 Multi-Step AI 规划器后端接口（SSE \+ 离线确定性兜底）

- **状态**：Approved  
- **分支**：`feat/009a1-ai-module-planner-api`  
- **优先级**：P2

## 1. 背景与目标

当前 `ai-modify` 仅面向单页 `PdeSchema` 输出 `ops[]`，无法一句话生成跨表关系、跨字典、跨父子页面与审批流的完整业务模块。本单新增 `POST /api/v1/pde/projects/{project_id}/ai-plan-module`（SSE 流式推送步骤与规划草案），并提供无 `LLM_API_KEY` 时的离线确定性兜底模板，确保可稳定离线测试。

## 2. 精确改造契约

1. **新建 `backend/src/schemas/pde_planner.py`**（`<= 90` 行）：  
   - `AiModulePlanRequest(BaseModel)`: `prompt: str = Field(min_length=2, max_length=2000)`, `module_slug: str | None = None`  
   - `AiModulePlanBundle(BaseModel)`: `module_name: str`, `summary: str`, `source: Literal["llm", "fallback"]`, `tables: list[dict[str, Any]]`, `relations: list[dict[str, Any]]`, `dicts: list[dict[str, Any]]`, `pages: list[dict[str, Any]]`  
2. **新建 `backend/src/services/pde_planner_service.py`**（`<= 190` 行）：  
   - 导出 `PdePlannerService(http_client)`：  
     - `build_fallback_plan(prompt: str, project_code: str, module_slug: str | None = None) -> AiModulePlanBundle`：确定性规则生成完整模块草案（含 1 张主表 \+ 1 张 1:N 明细子表 \+ 1 条 `1:N` 关系 \+ 1 套审批状态字典 \+ 3 个页面：台账列表 `admin`、申请表单子页 `form`、分级审批流 `flow`，且主表 `admin` 页已设 `boundWorkflowPageId`）；  
     - `stream_plan_module(prompt: str, project_code: str, module_slug: str | None = None)`：异步生成器，按固定 SSE 格式推送 `event: step`（`1/4 规划表结构与关系`、`2/4 规划项目字典`、`3/4 规划父子页面与审批流`、`4/4 规划草案组装完成`）与 `event: result`（完整 `AiModulePlanBundle` JSON）；无有效 `settings.llm_api_key` 时直接走 `build_fallback_plan`，有 Key 时调用 LLM 生成 JSON 并在解析失败时自动降级兜底。  
3. **新建 `backend/src/api/pde_planner.py`**（`<= 60` 行）并挂载到 **`backend/src/api/__init__.py`**：  
   - `router = APIRouter(prefix="/projects/{project_id}", tags=["pde-ai-planner"])`；  
   - `POST /ai-plan-module`（实际路径 `POST /api/v1/pde/projects/{project_id}/ai-plan-module`），使用 `Depends(require_writable)` 拦截 `readonly`，返回 `StreamingResponse(..., media_type="text/event-stream")`。  
4. **同步更新 `docs/API_SPEC.md`**：登记 `POST /api/v1/pde/projects/{project_id}/ai-plan-module`。  
5. **新建 `backend/tests/test_009a1_ai_planner_api.py`**（`<= 140` 行）：离线测试 SSE 推送序列、兜底草案结构完整性与 `readonly` 403 拦截。

## 3. 严禁触碰的红线

- 严禁修改 `backend/src/api/pde.py`、`backend/src/services/pde_ai_service.py`、`backend/src/main.py`。  
- 接口仅返回规划草案，**不在规划阶段直接写库**（由前端确认弹窗勾选后按需落库）。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`LLM_API_KEY=""` 时调用 `POST /api/v1/pde/projects/{project_id}/ai-plan-module` 返回 `200` 且 `text/event-stream` 包含 `event: step` 与 `event: result`。  
- `TC-02`：`event: result` 负载包含非空 `tables`（`>= 2`）、`relations`（含 `1:N`）、`dicts`（`>= 1`）、`pages`（含 `admin`/`form`/`flow` 且 `source == "fallback"`）。  
- `TC-03`：`readonly` 角色调用返回 `403`；全部新文件 `<= 200` 行；`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `009a1`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/009a1-ai-module-planner-api.md`、`backend/src/api/__init__.py`、`docs/API_SPEC.md`，切出分支 `feat/009a1-ai-module-planner-api`。  
2. 并发新建 `backend/src/schemas/pde_planner.py`、`backend/src/services/pde_planner_service.py`、`backend/src/api/pde_planner.py`，更新 `backend/src/api/__init__.py` 与 `docs/API_SPEC.md`，并新建 `backend/tests/test_009a1_ai_planner_api.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。