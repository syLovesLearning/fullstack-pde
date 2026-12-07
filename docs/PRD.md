# Fullstack PDE — 已完成功能文档基座（Feature Baseline / PRD）

> **基线提交**：`9bf6423`（`main` 分支）｜**盘点日期**：2026-12-07
> **定位**：本文档基于当前仓库真实源码整理，作为后续需求拆单、回归验收与架构演进的唯一功能基线。

---

## 1. 产品定位与核心工程理念

`fullstack-pde`（Prototype Driven Engineering Studio）是一个**原型驱动全栈开发工作台**，聚焦“低门槛建模 → 实时交互演示 → 一键生成可维护前后端代码”的闭环：

- **技术栈**：后端 FastAPI + PostgreSQL（`psycopg3` 异步连接池，原生 SQL 无 ORM，端口 `8002`）；前端 Vue 3.5 + TypeScript + Vite + pnpm（子路径 `/pde/`，端口 `5176`）。
- **三文件共生与安全隔离契约**（见 `CLAUDE.md`）：
  - `*.schema.json` / `*.generated.vue`（及后端 `generated/`）：由 PDE 自动生成与覆盖；
  - `*.logic.ts`（前端）与 `*_service.py`（后端）：仅首次初始化生成桩文件，后续增量同步**永不覆盖**，承载复杂业务逻辑；
  - `src/pde-runtime/`：公共状态机、请求适配器与错误定位基建，随 PDE 统一升级。

---

## 2. 系统导航与功能模块总览

| 模块编号 | 入口 / 组件 | 核心能力摘要 | 当前状态 |
| :--- | :--- | :--- | :--- |
| **M1** | `App.vue` / `PasscodeGate.vue` / `api/auth.py` | 开发一键切角色、口令门、注册/登录、JWT 读写权限隔离 | 已完成 |
| **M2** | `PdeProjectManager.vue` / `PageMenuSidebar.vue` | 多项目 CRUD、默认 4 页种子初始化、父子页面树、复制/合并 Tab、父页字段同步 | 已完成 |
| **M3** | `PdeStudioView.vue` / `AdminCanvas` / `FlowCanvas` / `ScreenCanvas` | 四类画布可视化编辑、区块模板、字段契约与 Element 组件属性配置、独立 HTML 导出 | 已完成 |
| **M4** | `AiChatDrawer.vue` / `pde_ai_service.py` / `pdeOpsApplier.ts` | 声明式 14 种原子操作 `ops[]` AI 改页、Schema 裁剪、无 Key 规则兜底、画布高亮确认 | 已完成 |
| **M5** | `VisionImportView.vue` / `from-image(-stream)` | 截图上传 → 多模型 SSE 流式识图建页、字段勾选过滤、新建/合并入页、本地历史与 Trace | 已完成 |
| **M6** | `SqlFieldImportView.vue` | 粘贴 `CREATE TABLE` SQL DDL 自动解析字段/类型/组件映射并批量建页或导入 | 已完成 |
| **M7** | `DemoPreviewModal.vue` / `actionRunner.ts` / `mockApiEngine.ts` | 实时可交互原型演示（新增/编辑/只读态、多级跳转、弹窗栈、联动/公式、Mock 接口日志） | 已完成 |
| **M8** | `VersionDiffModal.vue` / `VersionDiffBody.vue` / `schemaVersionDiff.ts` | 页面版本快照保存、A/B 语义级 Diff 对比、勾选补丁局部应用、整页回滚 | 已完成 |
| **M9** | `CodegenPreviewModal.vue` / `frontendExporter.ts` / `backendExporter.ts` / `sync_from_downloads.py` | Vue3+Element Plus 与 FastAPI 全栈代码预览、3 类 Zip 导出、一键安全同步到本地目录 | 已完成 |
| **M10** | `ApiTester.vue` / `build.py` / `run.py` / `getLogs.py` | 内置接口测试台、一键开发启停、生产打包部署、线上日志拉取、代码地图生成 | 已完成 |

---

## 3. 分模块已完成功能明细

### M1. 鉴权与权限门禁
- **多模式登录**：通过 `GET /api/v1/auth/mode` 区分 `dev` / `prod` 与口令门开关；支持 `dev` 模式一键切换 `admin` / `user` / `readonly` 角色、口令门登录（`PasscodeGate.vue`）、正式账号注册（禁止注册 `admin`）与 PBKDF2 密码登录。
- **读写权限控制**：后端通过 `get_current_auth`（登录读）与 `require_writable`（拦截 `readonly` 写操作）做统一路由守卫；前端按 `role` 自动隐藏/禁用保存、回滚、补丁应用等写按钮。

### M2. 多项目与页面树持久化
- **项目管理（`PdeProjectManager.vue`）**：支持项目列表、新建（可选 `seed_default_pages` 初始化 4 类演示页）、重命名/改描述、级联删除；首次进入无项目时自动初始化默认演示套件。
- **页面树管理（`PageMenuSidebar.vue`）**：支持父子层级页面、新建页面/子页面（继承父页字段模型）、复制页面、删除页面、多页面合并为 `TabGroup` 容器，以及子页一键「⇅ 从父页同步字段」（增量同步，不删子页扩展字段）。

### M3. PDE 原型工作台与四类画布
- **四类画布**：
  - 中后台列表/表单页（`AdminCanvas.vue` + `BlockRenderer.vue`）：支持 `FilterBar`、`ButtonBar`、`DataTable`、`FormSection`、`DetailCard`、`StatCards`、`StepFlow`、`ChartPanel`、`TabGroup` 区块新增与配置；
  - 审批流画布（`FlowCanvas.vue` + `WorkflowConfigPanel.vue`）：节点增删、拖拽定位、连线与审批角色/条件配置；
  - 数据大屏画布（`ScreenCanvas.vue`）：大屏主题（如 `dark-tech` / `light-clean`）与画布尺寸配置。
- **领域模型与组件属性**：
  - `DomainModelPanel.vue` + `FieldUiPropsEditor.vue`：管理字段类型、来源（用户输入 / 外部接口 `apiSource` / 公式计算 `computeSpec`）、校验规则、确认状态、Element 组件映射（`elementComponentCatalog.ts`）与字段联动事件（`FieldEventRule`）；
  - `reusableFields.ts`：支持常用字段预设的本地保存、复用与删除；
  - `PageMetaPanel.vue` / `BlockConfigPanel.vue`：页面元信息与区块属性配置；
  - `htmlExporter.ts`：一键导出当前页面为独立单文件 HTML。

### M4. AI 声明式改页引擎
- **后端（`pde_ai_service.py` + `POST .../ai-modify`）**：
  - 调用前通过 `prune_schema_for_llm` 按 `pageKind` 裁剪无关画布并截断 `mockData` 降本防幻觉；
  - 严格采用**声明式 14 种原子操作 `ops[]`**（`batch_add_fields`、`add_field`、`update_field`、`remove_field`、`add_block`、`update_block_layout`、`unbind_field`、`update_block`、`remove_block`、`add_button`、`remove_button`、`flow_op`、`update_meta`、`create_subpage`、`sync_from_parent`、`update_field_events`、`update_button_action`），严禁生成可执行 JS；
  - 支持问答查询模式（`mode: "query"`）与无 LLM Key 时的本地规则兜底，内置截断 JSON 自动修复。
- **前端（`AiChatDrawer.vue` + `pdeOpsApplier.ts`）**：
  - 确定性 Reducer 执行 `ops[]` 并校验 Schema 合法性；
  - 支持在画布上点击引用元素（`@cite` 传入 `focused_snippets`）；
  - 修改后自动高亮受影响的页面/区块/节点，提供「✓ 确认 AI 改动」按钮一键清除高亮。

### M5. 识图建页（Vision Import）
- **独立视图（`VisionImportView.vue`）**：
  - 支持上传/粘贴页面截图（Base64）+ 补充提示词，选择视觉模型（`GLM-5.4` / `GLM-5.3-Flash` / `GLM-4V-Plus` / `GLM-4V-Flash`）与目标项目/父页；
  - 对接 `POST .../pages/from-image-stream`（SSE 流式推送阶段日志与结果）及非流式 `from-image`；
  - 识别结果支持字段逐项勾选/全选过滤，支持「新建页面」或「合并字段到已有页面」并自动绑定区块；
  - 本地 `localStorage` 保存识图历史记录，支持查看与一键复制完整 `debugTrace`。

### M6. SQL DDL 字段录入
- **独立视图（`SqlFieldImportView.vue`）**：
  - 内置示例 `CREATE TABLE` 语句，支持粘贴任意建表 SQL 自动解析表名、表注释、列名、字段注释；
  - 自动推断字段数据类型与默认 UI 组件（`tinyint(1)/bool → switch`、`decimal/int → number`、`date/time → date`、`text/json → textarea`、`enum → select`、`varchar → input`）；
  - 支持勾选字段后新建 `admin`/`form` 页面或增量导入已有页面，并自动绑定到表格/表单/筛选区块。

### M7. 实时交互演示与 Mock 引擎
- **交互演示弹窗（`DemoPreviewModal.vue` + `actionRunner.ts` + `mockApiEngine.ts` + `previewRuntime.ts`）**：
  - 支持顶部一键切换页面运行态：**新增态（`create`）/ 编辑态（`edit`）/ 只读态（`view`）**；
  - 支持 `TabGroup` 切换、按钮动作执行（`navigate` 页内跳转带历史返回面包屑、`openModal` 多层子页面弹窗栈、`apiRequest` 模拟调用、`uiAction`、`hook` 提示）；
  - 支持字段联动事件（`onChange` / `onBlur` / `onEnter` → `setFieldValue` / `compute` / `setFieldState` / `reloadOptions` / `triggerSearch`）与公式字段实时重算；
  - 内置 Mock 数据生成器（一键重新生成 5 条并支持回写同步到页面）与接口模拟日志抽屉。

### M8. 版本快照与语义级 Diff
- **版本与对比弹窗（`VersionDiffModal.vue` + `VersionDiffBody.vue` + `schemaVersionDiff.ts`）**：
  - 支持随时将当前工作区保存为历史快照，支持整页回滚至任意历史版本；
  - 支持任选 A（基准）与 B（目标）版本（含当前实时草稿）做结构化语义 Diff 与行级文本 Diff；
  - 支持按差异补丁项（`DiffPatchItem`）**勾选局部变更并一键应用到当前页**，无需整页覆盖。

### M9. 全栈代码生成与本地安全增量同步
- **前端代码生成（`frontendExporter.ts`）**：生成 Vue 3 + TS + Element Plus 三文件（`*.generated.vue`、`*.schema.json`、`*.logic.ts` 桩）、路由表、`pde-runtime` 基建与项目脚手架。
- **后端代码生成（`backendExporter.ts`）**：按 `biz-workbench` 规范生成 FastAPI 路由、Pydantic Schema、显式异步 SQL Repository、DDL 与 `*_service.py` 桩。
- **预览与多模式导出（`CodegenPreviewModal.vue` + `POST /api/v1/pde/export-frontend-zip`）**：
  - 左侧文件树分类预览，标注「🛡️ 永不覆盖 / 🔧 框架基建 / ⚡ 自动覆盖」并支持单文件复制；
  - 支持 3 种 Zip 导出：`仅更新前端基建`、`独立底座骨架`、`全栈增量包（1 个 Zip 解开用）`。
- **本地工程安全同步**：
  - 在线直写：`POST /api/v1/pde/sync-to-local` 直接同步到指定本地目录并可选归档备份 Zip，跳过已存在的 `*.logic.ts`；
  - 离线脚本：`sync_from_downloads.py` + `pde_sync.config.json` 自动从下载目录抓取最新 Zip 安全覆盖 `generated` 层并保护 `*.logic.ts` 与 `*_service.py`。

### M10. 接口测试台与工程脚本
- `ApiTester.vue`：内置可视化 REST 接口调试台；
- `run.py` / `Makefile`：跨平台一键启动前后端；`build.py`：生产构建打包与 `--deploy` 部署；`getLogs.py`：拉取线上日志；`scripts/gen_code_index.py`：自动生成 `docs/CODE_INDEX.md`。

---

## 4. 后端 REST 接口实际清单（以 `backend/src/api/` 为准）

> 全部接口的请求体/响应契约详见 `docs/API_SPEC.md`，并由 `backend/tests/test_api_spec_sync.py` 与 `src.main.app` 实际路由做防漂移核对。

| Method | Path | 说明 | `API_SPEC.md` 同步状态 |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | 健康检查 | 已同步 |
| `GET/POST` | `/api/v1/auth/{mode,dev-login,passcode-login,register,login,me}` | 鉴权与用户信息（6 个接口） | 已同步 |
| `GET/POST/PUT/DELETE` | `/api/v1/pde/projects[/{project_id}]` | 项目 CRUD（4 个接口） | 已同步 |
| `GET/POST/PUT/DELETE` | `/api/v1/pde/projects/{project_id}/pages[/{page_id}]` | 页面 CRUD（4 个接口） | 已同步 |
| `GET/POST` | `/api/v1/pde/projects/{project_id}/pages/{page_id}/versions[/{version_id}/rollback]` | 版本列表、创建快照、回滚（3 个接口） | 已同步 |
| `POST` | `/api/v1/pde/projects/{project_id}/pages/{page_id}/ai-modify` | AI 声明式 `ops[]` 改页，返回 `{mode, summary, ops[], source}` | 已同步（fix-003 修正，移除旧版可执行 JS 补丁描述） |
| `POST` | `/api/v1/pde/projects/{project_id}/pages/from-image` | 识图建页（非流式） | 已同步（fix-003 补录） |
| `POST` | `/api/v1/pde/projects/{project_id}/pages/from-image-stream` | 识图建页（SSE 流式） | 已同步（fix-003 补录） |
| `POST` | `/api/v1/pde/export-frontend-zip` | 打包导出前端/全栈 Zip | 已同步（fix-003 补录） |
| `POST` | `/api/v1/pde/sync-to-local` | 一键安全同步生成代码到本地目录 | 已同步（fix-003 补录） |
| `GET/PUT/DELETE` | `/api/v1/pde/projects/{project_id}/dicts[/{dict_code}]` | 项目级字典接口（002c，3 个接口） | 已同步（fix-003 补录） |
| `GET/PUT` | `/api/v1/pde/projects/{project_id}/models` | 项目 SQL 表结构与关系接口（004a，2 个接口） | 已同步（fix-003 补录） |

---

## 5. 当前已知基线瑕疵与技术债（盘点实证）

1. **前端类型检查已清零**：`vue-tsc --noEmit` 全仓 0 error（fix-003 已核验；基线期 `client.ts` / `frontendExporter.ts` / `PdeStudioView.vue` 的 4 处报错均已修复）。
2. **文档已对齐（fix-003）**：`docs/API_SPEC.md` 补齐识图建页、Zip 导出、本地同步、项目字典（002c）与 SQL 表模型（004a）共 9 个接口，`ai-modify` 响应契约修正为 `{mode, summary, ops[], source}`；`docs/ARCHITECTURE.md` 已补全 `pde_dict.py`、`pde_model.py`、`pde_ai_service.py`、`VisionImportView.vue`、`SqlFieldImportView.vue`、`SqlModelsSidebar.vue`、`DemoPreviewModal.vue`、`CodegenPreviewModal.vue`、`VersionDiffModal.vue`、`sqlDdlParser.ts`、`relationFormGenerator.ts`。
3. **接口防漂移已接入**：新增 `backend/tests/test_api_spec_sync.py`，将 `src.main.app` 中全部 `/api/v1/` 路由与 `docs/API_SPEC.md` 自动核对，文档漂移将直接导致门禁失败。
4. **测试覆盖仍偏薄**：`backend/tests/` 现有 `test_api_smoke.py` 与 `test_api_spec_sync.py`，仍缺少针对 AI Ops 裁剪/兜底、本地安全同步、前端代码生成器等核心链路的深度单测。
5. **单文件膨胀**：全仓已有 22 个文件超过 200 行（最重为 `frontendExporter.ts` 1208L、`DemoPreviewModal.vue` 1116L、`PdeStudioView.vue` 842L、`pde_ai_service.py` 781L、`backendExporter.ts` 749L、`pdeOpsApplier.ts` 650L），已在 `scripts/verify.py` 存量豁免；后续拆单时优先拆独立小文件，严禁继续大幅堆砌。
