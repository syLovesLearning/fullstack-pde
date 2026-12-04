# CLAUDE.md — Monorepo 全局记忆入口（唯一真相源）

> **所有 AI 编程助手（Claude Code / Cursor / Codex / Antigravity）必读**：动手改代码前，先读本文件与 `docs/CODE_INDEX.md` 精准定位目标文件，禁止全仓盲目扫描源码。人与 AI 共用同一份文档（简练中文业务语义 + 英文代码标识）。

## 1. 仓库拓扑

- `backend/`：Python 3.11+ + FastAPI + PostgreSQL (`psycopg3` 显式异步 SQL，无 ORM、无 Redis)。
- `frontend/`：Vue 3.5 + TypeScript + Vite + pnpm（生产部署路径 `/pde/`）。
- `docs/`：`ARCHITECTURE.md`（分层与穿透）、`API_SPEC.md`（前后端唯一契约）、`CODE_INDEX.md`（AST 自动代码地图）。
- `deploy/`：`nginx.location.conf`、systemd 服务配置 `fullstack-pde.service`、`server_deploy.sh`。
- `scripts/`：`gen_code_index.py`。

## 2. 核心架构边界与 Agent 开发铁律

1. **三文件共生与安全隔离契约（生成业务代码与后续 Agent 迭代第一铁律）**：
   - **布局与结构变更**（新增字段、改标题、调网格、加插槽）：只改 `*.schema.json` 或通过 PDE 重新生成覆盖 `*.generated.vue`，**严禁手改 `*.generated.vue`**。
   - **业务逻辑与复杂交互**（多接口串联、自定义计算、状态流转、第三方硬件调用）：**只允许修改对应页面目录下的 `*.logic.ts`**（前端）或 `*_service.py`（后端），同步脚本与代码生成器**永不覆盖**这些手写文件。
   - **框架基建升级**：公共状态机与请求适配器沉淀在 `src/pde-runtime/`，修改基建时不得破坏 `PdePageContext` 导出签名。
2. **先定位、后读码**：先查 `docs/CODE_INDEX.md` 找到导出符号与文件路径，只打开需要修改的 1~2 个文件。
3. **契约先行**：任何 REST 路由变更，必须先更新 `docs/API_SPEC.md`，再改 `backend/src/api/` 与 `frontend/src/api/`。
4. **禁止黑盒封装与抽象过度**：严禁引入 ORM；不在 `schema.json` 中发明复杂控制流方言，差异化 UI 用 `<slot name="custom_xxx" />`，差异化逻辑下沉到 `*.logic.ts`。
5. **改后刷新索引**：新增或重命名文件/函数后，执行 `python3 scripts/gen_code_index.py` 刷新 `docs/CODE_INDEX.md`。

## 3. 常用命令

- 全栈开发启动：`make dev`（后端 `8002` + 前端 `5176`）
- 后端数据库同步：`make migrate`
- 后端测试：`make test`
- 打包生产包：`python3 build.py`（加 `--deploy` 一键上传部署）
- 拉取线上日志：`python3 getLogs.py`
- 刷新代码地图：`python3 scripts/gen_code_index.py`

## 4. 业务底座（biz-workbench）已定型数据与接口契约（唯一标准）

1. **数据库规范（PostgreSQL + `psycopg3` 异步无 ORM）**：
   - 主键统一为 `id BIGSERIAL PRIMARY KEY`；
   - 软删除统一为 `is_deleted BOOLEAN NOT NULL DEFAULT FALSE`；
   - 审计时间统一为 `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()` 与 `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`；
   - 标记 `searchable: true` 的字段自动生成 `idx_<table>_<col>` 索引。
2. **REST 接口响应契约**：
   - 分页列表 `GET /api/<route>` 统一返回 `{ "list": [...], "total": <int> }`；
   - 单条详情 `GET /api/<route>/{id}` 返回行对象（不存在返回 `404`）；
   - 新增 `POST /api/<route>`、修改 `PUT /api/<route>/{id}` 返回最新行对象；软删除 `DELETE /api/<route>/{id}` 返回 `{ "deleted": true }`。
3. **底座骨架与增量代码物理分离**：
   - 底座骨架（`biz-workbench` 的 `frontend/src/pde-runtime/`、`frontend/src/App.vue`、`backend/src/main.py`、`backend/src/infra/`、`run.py`）独立维护、保持稳定；
   - 日常迭代只导出**单一全栈增量包（`biz-workbench-safe-sync.zip`）**，通过 `python3 sync_from_downloads.py` 解压覆盖前后端 `generated` 层，并严格跳过已存在的 `*.logic.ts` 与 `*_service.py`。
