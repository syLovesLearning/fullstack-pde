---
ticket: "002c"
depends_on:
  - "002b"
allowed_files:
  - backend/scripts/init_db.sql
  - backend/src/schemas/pde_dict.py
  - backend/src/repositories/pde_dict_repo.py
  - backend/src/api/pde_dict.py
  - backend/src/api/__init__.py
  - backend/tests/test_002c_project_dict.py
max_files: 6
---
# 002c-project-dict-registry

- **状态**：Approved
- **提出日期**：2026-12-07
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `002c-project-dict-registry`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/002c-project-dict-registry.md`、`backend/scripts/init_db.sql`、`backend/src/api/__init__.py`、`backend/src/api/deps.py`，并从 `main` 切出 `feat/002c-project-dict-registry`。
2. 【第 2 轮并发改码 + 写考卷】严格按第 2~3 节契约修改 `init_db.sql`、`api/__init__.py`，新增 `schemas/pde_dict.py`、`repositories/pde_dict_repo.py`、`api/pde_dict.py` 与 `backend/tests/test_002c_project_dict.py`（每个新 `.py` 文件严格 `<= 200` 行）。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
落地需求 #7 的后端底座：**按项目隔离的 PostgreSQL 字典表（`pde_project_dicts`）与 REST CRUD 接口**，为后续前端页面字段直接绑定 `dictCode`（一处维护、全项目联动）提供持久化支撑。

## 2. 精确契约与修改指南（新文件 `<= 200` 行）

### 2.1 修改 `backend/scripts/init_db.sql`
- 追加建表语句：
  ```sql
  CREATE TABLE IF NOT EXISTS pde_project_dicts (
      id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      project_id  UUID NOT NULL REFERENCES pde_projects(id) ON DELETE CASCADE,
      dict_code   TEXT NOT NULL,
      dict_name   TEXT NOT NULL,
      description TEXT NOT NULL DEFAULT '',
      options_json JSONB NOT NULL DEFAULT '[]'::jsonb,
      updated_by  UUID REFERENCES users(id) ON DELETE SET NULL,
      updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
      UNIQUE (project_id, dict_code)
  );
  ```

### 2.2 新增 `backend/src/schemas/pde_dict.py`（`<= 60` 行）
- `DictOptionItem(BaseModel)`: `value: str`, `label: str`, `color: Literal["blue", "green", "amber", "red", "gray"] = "blue"`
- `ProjectDictUpsert(BaseModel)`: `dict_name: str = Field(min_length=1, max_length=120)`, `description: str = ""`, `options: list[DictOptionItem] = Field(default_factory=list)`

### 2.3 新增 `backend/src/repositories/pde_dict_repo.py`（`<= 100` 行）
- `PdeDictRepo(pool: AsyncConnectionPool)`（显式异步 SQL，无 ORM）：
  - `list_dicts(project_id: UUID) -> list[dict[str, Any]]`
  - `upsert_dict(project_id: UUID, dict_code: str, dict_name: str, description: str, options_json: list[dict[str, Any]], user_id: UUID) -> dict[str, Any]`
  - `delete_dict(project_id: UUID, dict_code: str) -> bool`

### 2.4 新增 `backend/src/api/pde_dict.py`（`<= 90` 行）并挂载至 `backend/src/api/__init__.py`
- 路由前缀 `/api/v1/pde/projects/{project_id}/dicts`：
  - `GET ""`：需 `get_current_auth`，返回项目字典列表；
  - `PUT "/{dict_code}"`：需 `require_writable`，调用 `upsert_dict` 并返回最新字典对象；
  - `DELETE "/{dict_code}"`：需 `require_writable`，不存在返回 `404`，成功返回 `{"deleted": True}`。
- 通过局部依赖 `get_pde_dict_repo(request: Request) -> PdeDictRepo` 从 `request.app.state.pg_pool` 构造（**禁止修改 `deps.py`**）。

## 3. 允许修改文件与红线
- **允许新增**：`backend/src/schemas/pde_dict.py`、`backend/src/repositories/pde_dict_repo.py`、`backend/src/api/pde_dict.py`、`backend/tests/test_002c_project_dict.py`
- **允许修改**：`backend/scripts/init_db.sql`、`backend/src/api/__init__.py`
- **严禁触碰**：`backend/src/api/deps.py`、`backend/src/api/pde.py`、`frontend/`、历史测试；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_002c_project_dict.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 未携带 Token 请求 `GET /api/v1/pde/projects/{project_id}/dicts` | 返回 `401` |
| TC-02 | `readonly` 角色请求 `PUT .../dicts/bid_status` | 返回 `403`（`require_writable` 拦截） |
| TC-03 | `admin` 角色 `PUT` 创建/更新字典 → `GET` 列表查询 → `DELETE` 删除及重复删除 `404` | 依次返回 `200`（含 `options`）、列表长度 `1`、`{"deleted": True}`、`404` |
