# ARCHITECTURE.md — Fullstack PDE 分层架构说明

## 1. 整体定位

`fullstack-pde` 延续 `fullstack-bom` 的透明全栈工程风格，剔除 BOM / RAG / Redis / 3D / 动态菜单等无关重型组件，聚焦 **PDE（Prototype Driven Engineering）原型工作台与 PostgreSQL 持久化**。

## 2. 后端分层 (`backend/src/`)

- `config.py`：基于 `pydantic-settings` 读取 `backend/.env`，单库 `PG_DSN` + JWT/口令门配置。
- `infra/`：`postgres.py`（`psycopg3` 异步连接池）、`migrate.py`（幂等建库并执行 `scripts/init_db.sql`）与 `http_client.py`（全局 HTTPX 异步连接池，供 LLM / 视觉模型长耗时调用复用）。
- `schemas/`：Pydantic 请求与鉴权模型（`auth.py`、`pde.py`、`pde_dict.py`、`pde_model.py`）。
- `repositories/`：显式 SQL 数据仓库（`user_repo.py`、`pde_repo.py`、`pde_dict_repo.py`、`pde_model_repo.py`），禁止 ORM 黑盒。
- `services/`：
  - `pde_seed.py`：默认 4 类示例页面种子数据；
  - `pde_service.py`：项目/页面/版本快照业务编排；
  - `pde_ai_service.py`：AI Ops 改页与识图建页服务（`prune_schema_for_llm` 按页面类型裁剪 JSON、声明式 14+ 种原子 `ops` 规范注入、调用 LLM / 视觉模型生成，无 Key 时规则兜底）。
- `api/`：FastAPI 路由层：
  - `auth.py`（鉴权）、`deps.py`（依赖注入装配与 JWT 鉴权）、`pde.py`（项目/页面/版本快照/AI Ops/识图建页/Zip 导出/本地同步）；
  - `pde_dict.py`：项目级字典接口（002c），经 `api/__init__.py` 嵌套挂载至 `/api/v1/pde/projects/{project_id}/dicts`；
  - `pde_model.py`：项目 SQL 表结构与关系接口（004a），嵌套挂载至 `/api/v1/pde/projects/{project_id}/models`。
- 路由清单与请求/响应契约以 `docs/API_SPEC.md` 为准，并由 `backend/tests/test_api_spec_sync.py` 防漂移核对。

## 3. 前端分层 (`frontend/src/`)

- `App.vue`：延续 `fullstack-bom` 深蓝侧边栏 + 顶栏布局壳子，内置静态导航（PDE 原型工作台、项目管理、接口测试台）与 `PasscodeGate` / 登录注册弹窗。
- `api/`：`client.ts`（支持 `import.meta.env.BASE_URL`，适配 `/pde/` 子路径）与 `pdeClient.ts`（PDE 项目/页面/版本/识图 REST 封装）。
- `views/PdeStudioView.vue`：PDE 主工作台，整合左侧页面树（右键建子页）、四类画布（`AdminCanvas` / `FlowCanvas` / `ScreenCanvas`）、右侧属性/字段契约/页面版本快照/JSON 面板、HTML 导出、本地模拟 AI 修改器与后端持久化保存。
- `views/VisionImportView.vue`（M5）：截图上传 → 视觉模型 SSE 流式识图建页，字段勾选过滤、新建/合并入页、本地历史与 `debugTrace` 查看。
- `views/SqlFieldImportView.vue`（M6）：粘贴 `CREATE TABLE` SQL DDL 自动解析字段/类型/组件映射，批量建页或增量导入。
- `components/SqlModelsSidebar.vue`（004a）：SQL 表结构/关系侧边栏编辑器，配合 `utils/sqlDdlParser.ts`（多表 DDL 解析）与 `utils/relationFormGenerator.ts`（由表关系一键生成表单页 Schema，004c）。
- `components/DemoPreviewModal.vue`（M7）：实时可交互原型演示（新增/编辑/只读态、多级跳转、弹窗栈、联动/公式、Mock 接口日志），依赖 `utils/actionRunner.ts` / `mockApiEngine.ts` / `previewRuntime.ts`。
- `components/CodegenPreviewModal.vue`（M9）：Vue3 + Element Plus 与 FastAPI 全栈代码预览、3 类 Zip 导出与一键安全同步到本地目录，依赖 `utils/frontendExporter.ts` / `backendExporter.ts`。
- `components/VersionDiffModal.vue` + `VersionDiffBody.vue`（M8）：版本快照 A/B 语义级 Diff、勾选补丁局部应用与整页回滚，依赖 `utils/schemaVersionDiff.ts`。
