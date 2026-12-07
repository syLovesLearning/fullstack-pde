---
depends_on: [fix-003]
allowed_files:
- backend/src/schemas/pde_reverse_sync.py
- backend/src/services/pde_reverse_sync_service.py
- backend/src/api/pde_reverse_sync.py
- backend/src/api/**init**.py
- docs/API_SPEC.md
- backend/tests/test_008a1_reverse_sync_api.py
max_files: 6
---

# 008a1：Code-to-Schema 反向同步后端扫描服务与 REST 接口

- **状态**：InReview  
- **分支**：`feat/008a1-reverse-sync-scanner-api`  
- **优先级**：P2

## 1. 背景与目标

当前 PDE 仅支持单向同步（`sync-to-local`），当研发在本地修改 `*.schema.json` 或在 `*.logic.ts` / `*_service.py` 中新增自定义钩子函数时，PDE 无法感知。本单新增 `POST /api/v1/pde/reverse-sync-from-local` 扫描接口，安全解析本地工程中的 Schema 与手写 Hook 清单（只读扫描，绝不修改本地文件）。

## 2. 精确改造契约

1. **新建 `backend/src/schemas/pde_reverse_sync.py`**（`<= 80` 行）：  
   - `ReverseSyncRequest(BaseModel)`: `target_dir: str = Field(min_length=1)`  
   - `HookItem(BaseModel)`: `name: str`, `source_file: str`, `kind: Literal["frontend", "backend"]`, `signature: str = ""`  
   - `ScannedSchemaItem(BaseModel)`: `page_id: str`, `page_name: str`, `source_file: str`, `schema_json: dict[str, Any]`  
   - `ReverseSyncResponse(BaseModel)`: `target_root: str`, `hooks: list[HookItem]`, `schemas: list[ScannedSchemaItem]`, `warnings: list[str]`  
2. **新建 `backend/src/services/pde_reverse_sync_service.py`**（`<= 160` 行）：  
   - 导出纯函数 `scan_local_workspace(target_dir: str) -> ReverseSyncResponse`：  
     - 校验 `target_root = Path(target_dir).expanduser().resolve()` 存在且为目录（不存在抛 `ValueError`）；  
     - 递归扫描（跳过 `node_modules`、`.venv`、`.git`、`dist`、`_pde_exports`）：  
       - `*.schema.json`：解析 JSON，校验含 `meta.pageId` 后加入 `schemas`（解析失败记入 `warnings`，不中断）；  
       - `*.logic.ts`：用正则提取 `use*Logic` 中导出/返回或 `const onXxx = async (...)` / `function onXxx(...)` 钩子函数名与参数签名（排除 `onFieldChange` 通用钩子），记为 `kind="frontend"`；  
       - `*_service.py`（排除 `generated/` 目录）：用 `ast.parse` 提取子类中重写或新增的非下划线 `async def` / `def` 方法名（排除 `before_create`、`before_update`），记为 `kind="backend"`。  
3. **新建 `backend/src/api/pde_reverse_sync.py`**（`<= 60` 行）并挂载到 **`backend/src/api/__init__.py`**：  
   - `router = APIRouter(tags=["pde-reverse-sync"])`，路由 `POST /reverse-sync-from-local`（经 `pde.router.include_router` 生效为 `POST /api/v1/pde/reverse-sync-from-local`）；  
   - 使用 `Depends(require_writable)` 拦截 `readonly` 角色；目录不存在返回 `400`。  
4. **同步更新 `docs/API_SPEC.md`**：补全 `POST /api/v1/pde/reverse-sync-from-local` 契约说明，保持 `test_api_spec_sync.py` 通过。  
5. **新建 `backend/tests/test_008a1_reverse_sync_api.py`**（`<= 150` 行）：使用 `tmp_path` 构造仿真本地工程目录测试扫描逻辑与权限拦截。

## 3. 严禁触碰的红线

- 严禁修改 `backend/src/api/pde.py`、`backend/src/main.py`；扫描服务必须只读，严禁写入或删除 `target_dir` 内任何文件。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`scan_local_workspace(tmp_path)` 能准确提取 `*.schema.json`、`*.logic.ts` 中的自定义 Hook 名与 `*_service.py` 中的子类方法名，并自动跳过 `node_modules/` 与 `generated/`。  
- `TC-02`：目录不存在时 `POST /api/v1/pde/reverse-sync-from-local` 返回 `400`；`readonly` 角色调用返回 `403`。  
- `TC-03`：损坏的 `.schema.json` 被记录在 `warnings` 中而非触发 `500`；`python scripts/verify.py` 全绿通过。

严格按 `AGENTS.md` 执行 `008a1`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/008a1-reverse-sync-scanner-api.md`、`backend/src/api/__init__.py`、`docs/API_SPEC.md`，切出分支 `feat/008a1-reverse-sync-scanner-api`。  
2. 并发新建 `backend/src/schemas/pde_reverse_sync.py`、`backend/src/services/pde_reverse_sync_service.py`、`backend/src/api/pde_reverse_sync.py`，更新 `backend/src/api/__init__.py` 与 `docs/API_SPEC.md`，并新建 `backend/tests/test_008a1_reverse_sync_api.py` 落实 `TC-01 ~ TC-03`（全部新文件 `<= 200` 行）。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。