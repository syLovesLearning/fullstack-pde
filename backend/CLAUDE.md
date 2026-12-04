# backend/CLAUDE.md — 后端工程与 Agent 开发规范

- **运行环境**：Python 3.11+ + FastAPI + `uvicorn`（默认端口 `8002`）。
- **数据层**：单库 PostgreSQL + `psycopg3` 异步连接池（`AsyncConnectionPool` + `dict_row`），严禁引入 ORM。
- **分层顺序与职责边界**：
  - `src/schemas/pde.py`：Pydantic 请求/响应模型与 `ALLOWED_PDE_OPS` 白名单。
  - `src/services/pde_ai_service.py`：大模型系统 Prompt、Schema 裁剪与 Ops 校验。
  - `src/api/pde.py`：REST 路由层（含 `/export-frontend-zip` 代码包导出接口），禁止在路由层写业务 SQL。
  - `src/repositories/pde_repo.py`：显式异步 SQL 持久化层。
- **Agent 修改铁律**：新增业务逻辑优先沉淀在 `services/` 层，保持 `api/` 薄路由与 `repositories/` 纯数据访问。
- **常用命令**：`ENV=dev .venv/bin/uvicorn src.main:app --reload --port 8002` / `PYTHONPATH=. .venv/bin/pytest -q`
