# ARCHITECTURE.md — Fullstack PDE 分层架构说明

## 1. 整体定位

`fullstack-pde` 延续 `fullstack-bom` 的透明全栈工程风格，剔除 BOM / RAG / Redis / 3D / 动态菜单等无关重型组件，聚焦 **PDE（Prototype Driven Engineering）原型工作台与 PostgreSQL 持久化**。

## 2. 后端分层 (`backend/src/`)

- `config.py`：基于 `pydantic-settings` 读取 `backend/.env`，单库 `PG_DSN` + JWT/口令门配置。
- `infra/`：`postgres.py`（`psycopg3` 异步连接池）与 `migrate.py`（幂等建库并执行 `scripts/init_db.sql`）。
- `schemas/`：Pydantic 请求与鉴权模型（`auth.py`、`pde.py`）。
- `repositories/`：显式 SQL 数据仓库（`user_repo.py`、`pde_repo.py`），禁止 ORM 黑盒。
- `services/`：`pde_seed.py`（默认 4 类示例页面种子数据）与 `pde_service.py`（项目/页面/版本快照业务编排）。
- `api/`：FastAPI 路由层（`auth.py`、`pde.py`、`deps.py`）。

## 3. 前端分层 (`frontend/src/`)

- `App.vue`：延续 `fullstack-bom` 深蓝侧边栏 + 顶栏布局壳子，内置静态导航（PDE 原型工作台、项目管理、接口测试台）与 `PasscodeGate` / 登录注册弹窗。
- `api/`：`client.ts`（支持 `import.meta.env.BASE_URL`，适配 `/pde/` 子路径）与 `pdeClient.ts`（PDE 项目/页面/版本 REST 封装）。
- `views/PdeStudioView.vue`：PDE 主工作台，整合左侧页面树（右键建子页）、四类画布（`AdminCanvas` / `FlowCanvas` / `ScreenCanvas`）、右侧属性/字段契约/页面版本快照/JSON 面板、HTML 导出、本地模拟 AI 修改器与后端持久化保存。
