# Fullstack PDE 代码概要（线上阅读版）

> **仓库**：`fullstack-pde`（`main` 分支，已完成 Stage 1–5 与 010a–010c UI 优化）
> **启动方式**：根目录运行 `python run.py`（前端 `http://localhost:5176/pde/` ｜ 后端 `http://127.0.0.1:8002/docs`）

---

## 一、项目定位与核心思想

Fullstack PDE 是一个 **Schema 驱动的全栈原型设计与代码生成工作台**。所有页面、区块、审批流、权限和前后端代码产出，均围绕同一份 JSON 契约（`PdeSchema`）流转：

1. **定义与引用分离**：页面级字段元数据集中定义在 `domainModel.entities[].fields: EntityField[]`，各界面区块（`FilterBar` / `DataTable` / `FormSection` / `DetailCard` / `EditableSubTable`）仅通过字段 `key` 引用，实现“一处改字段，全页与导出代码同步生效”。
2. **三文件共生代码生成**：导出 Vue3 代码时生成 `*.generated.vue`（模板，增量可覆盖）、`*.schema.json`（反向同步锚点）与 `*.logic.ts`（手写业务逻辑桩，**同步时永不覆盖**）；后端同理生成 `controller / base_service / service / repo / schema / sql`。
3. **AI 增量补丁（Ops）+ 多步模块规划**：AI 改页输出声明式 `ops[]` 补丁而非整页重写；AI 建模块通过 SSE 4 步流式规划多表关系、项目字典、父子页面与审批流，并支持无 Key 离线确定性兜底。

---

## 二、技术栈与启动链路

- **前端（`frontend/src/`）**：Vue 3 (`<script setup lang="ts">`) + TypeScript + Vite + Element Plus。
- **后端（`backend/src/`）**：FastAPI + `psycopg3` 异步连接池（无 ORM，显式 SQL）+ PostgreSQL + `httpx`。
- **工程门禁（`scripts/verify.py`）**：串联 `pytest`、`vue-tsc`、`vite build`、`vitest`、单文件 `<= 200` 行红线检查及 `CODE_INDEX.md` 自动生成。

---

## 三、核心目录与关键文件索引

### 1. 前端核心（`frontend/src/`）

| 分层 | 关键文件 | 核心职责 |
| :--- | :--- | :--- |
| **契约源头** | `types/pde.ts` | 定义 `PdeSchema`、`PdeBlock`、`EntityField`、`WorkflowNode`、`FieldPermissionSpec`、`ButtonPermissionSpec` 等全仓数据结构。 |
| **外壳与主工作台** | `App.vue`、`views/PdeStudioView.vue`、`components/StudioErrorBoundary.vue` | 可折叠双侧栏布局、鉴权/角色切换、顶栏工具分组与局部错误边界隔离。 |
| **AI 入口视图** | `views/VisionImportView.vue`、`views/SqlFieldImportView.vue`、`components/AiModulePlannerModal.vue`、`composables/useAiPlanStream.ts` | 识图建页、单表 SQL 录入、SSE 一句话模块规划（含计时与取消）。 |
| **画布与建模面板** | `components/AdminCanvas.vue`、`FlowCanvas.vue`、`ScreenCanvas.vue`、`EditableSubTable.vue`、`panels/DomainModelPanel.vue`、`panels/PageMetaPanel.vue` | 四类画布渲染、行内编辑子表、字段契约编辑、页面绑定审批流与状态字典推导。 |
| **多表 / 字典 / 治理** | `components/SqlModelsSidebar.vue`、`ProjectDictsSidebar.vue`、`PermissionMatrixModal.vue`、`ReverseSyncModal.vue`、`VersionDiffModal.vue` | 项目级多表关系维护、字典 CRUD、RBAC 权限矩阵、Code-to-Schema 反向同步、版本快照 Diff。 |
| **全栈代码生成引擎** | `utils/frontendExporter.ts`、`backendExporter.ts`、`backendRelationExporter.ts`、`dictExporter.ts`、`permissionExporter.ts`、`excelFrontendSnippet.ts`、`excelDictHelper.ts` | 将 `PdeSchema` 与多表关系编译为 Vue3 三文件、FastAPI 后端分层代码、字典常量、RBAC 守卫与 Excel 导入导出。 |
| **AI 补丁与演示运行时** | `utils/pdeOpsApplier.ts`、`actionRunner.ts`、`workflowRunner.ts`、`mockApiEngine.ts`、`subtableCompute.ts`、`demoPreviewRuntime.ts` | 应用 AI `ops[]` 补丁与高亮、字段联动/公式计算、审批流分支推演与 Mock 接口模拟。 |

### 2. 后端核心（`backend/src/`）

| 分层 | 关键文件 | 核心职责 |
| :--- | :--- | :--- |
| **入口与基建** | `main.py`、`config.py`、`infra/postgres.py`、`infra/http_client.py`、`infra/migrate.py` | `lifespan` 托管 PostgreSQL 与 HTTPX 连接池、`.env` 加载、自动建表迁移。 |
| **鉴权与依赖注入** | `api/auth.py`、`api/deps.py`、`repositories/user_repo.py` | 开发一键登录、口令门、正式注册登录、JWT 与 `admin/user/readonly` + 分组上下文注入。 |
| **核心业务接口** | `api/pde.py`、`api/pde_dict.py`、`api/pde_model.py`、`api/pde_planner.py`、`api/pde_reverse_sync.py` | 项目/页面/版本 CRUD、AI 改页与识图、项目字典、多表模型、SSE 模块规划、本地只读反向扫描。 |
| **服务与数据层** | `services/pde_service.py`、`pde_ai_service.py`（+ `fallback/prompts/vision_parser`）、`pde_planner_service.py`、`pde_reverse_sync_service.py`、`repositories/*_repo.py` | 业务编排、LLM 调用与离线兜底、显式异步 SQL 持久化。 |

---

## 四、推荐阅读顺序（快速上手）

1. **先看契约**：[`frontend/src/types/pde.ts`](file:///e:/code/Ai%20study/day-12-4/fullstack-pde/frontend/src/types/pde.ts) — 理解页面、区块、字段、权限、审批流如何建模。
2. **再看运行时与 AI 补丁**：`pdeOpsApplier.ts` → `actionRunner.ts` → `workflowRunner.ts` — 理解改页与演示态如何跑通。
3. **最后看代码生成与后端底座**：`frontendExporter.ts` → `backendExporter.ts` → `backend/src/main.py` + `api/pde.py` — 理解全栈代码如何落地与持久化。
