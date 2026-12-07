# API_SPEC.md — 前后端唯一接口契约

> 所有路径在生产环境通过 Nginx 挂载于 `/pde/api/...` 并反代至后端 `127.0.0.1:8002/api/...`。
> 本规范与 `backend/src/api/` 路由源码由 `backend/tests/test_api_spec_sync.py` 防漂移核对：`src.main.app` 中所有 `/api/v1/` 路由必须在此登记。

## 1. 健康检查与鉴权 (`/api/v1/auth`)

| Method | Path | 鉴权 | 说明 |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | 无 | 服务健康检查，返回 `{"status": "ok"}` |
| `GET` | `/api/v1/auth/mode` | 无 | 返回 `{"env": "dev"/"prod", "require_passcode": bool}` |
| `POST` | `/api/v1/auth/dev-login` | 无（仅 `ENV=dev`） | 一键签发指定角色开发 Token |
| `POST` | `/api/v1/auth/passcode-login` | 无 | 口令门登录（校验 `RESUME_ACCESS_KEY`） |
| `POST` | `/api/v1/auth/register` | 无 | 注册新用户（禁止注册 `admin`），请求体 `{username, password, role?, groups?}` |
| `POST` | `/api/v1/auth/login` | 无 | 账号密码登录，请求体 `{username, password}` |
| `GET` | `/api/v1/auth/me` | Bearer | 获取当前登录用户信息 |

登录/注册类接口统一返回 `{access_token, token_type: "bearer", user}`。

## 2. PDE 项目、页面、版本快照与 AI Ops (`/api/v1/pde`)

所有接口均需 `Authorization: Bearer <token>`；写操作（POST/PUT/DELETE）额外要求非 `readonly` 角色（`require_writable`）。

### 2.1 项目与页面 CRUD

| Method | Path | 请求体 / 响应摘要 |
| :--- | :--- | :--- |
| `GET` | `/api/v1/pde/projects` | 项目列表（首次为空时自动初始化默认演示项目与 4 个示例页面） |
| `POST` | `/api/v1/pde/projects` | 请求体 `{name, project_code?, description?, seed_default_pages?}`，返回 201 新项目 |
| `PUT` | `/api/v1/pde/projects/{project_id}` | 请求体 `{name, description?}`，返回更新后项目；不存在 404 |
| `DELETE` | `/api/v1/pde/projects/{project_id}` | 级联删除项目及页面与版本快照，返回 `{deleted: true}` |
| `GET` | `/api/v1/pde/projects/{project_id}/pages` | 页面列表（含完整 `schema_json`） |
| `POST` | `/api/v1/pde/projects/{project_id}/pages` | 请求体 `PdePageUpsert`（`page_id` 缺省自动生成），返回 201 页面记录 |
| `PUT` | `/api/v1/pde/projects/{project_id}/pages/{page_id}` | 保存/覆盖单个页面 `PdeSchema` JSON |
| `DELETE` | `/api/v1/pde/projects/{project_id}/pages/{page_id}` | 删除指定页面，返回 `{deleted: true}` |

### 2.2 版本快照

| Method | Path | 请求体 / 响应摘要 |
| :--- | :--- | :--- |
| `GET` | `/api/v1/pde/projects/{project_id}/pages/{page_id}/versions` | 历史版本快照列表 |
| `POST` | `/api/v1/pde/projects/{project_id}/pages/{page_id}/versions` | 请求体 `{version?, note?}`，为当前页面创建版本快照 |
| `POST` | `/api/v1/pde/projects/{project_id}/pages/{page_id}/versions/{version_id}/rollback` | 回滚页面至指定历史快照，返回回滚后页面记录 |

### 2.3 AI Ops 改页与识图建页

| Method | Path | 请求体 / 响应摘要 |
| :--- | :--- | :--- |
| `POST` | `/api/v1/pde/projects/{project_id}/pages/{page_id}/ai-modify` | 请求体 `{prompt, selected_id?, focused_snippets?, schema}`；返回 `{mode: "mutate"/"query", summary, ops: [], source: "llm"/"fallback"}`。仅支持声明式原子 `ops` 数组（详见 `schemas/pde.py` 的 `ALLOWED_PDE_OPS`），严禁生成可执行 JS |
| `POST` | `/api/v1/pde/projects/{project_id}/pages/from-image` | 识图建页（非流式）：请求体 `{image_base64, prompt?, parent_page_id?, vision_model?}`；返回 `{summary, page_schema, source}` |
| `POST` | `/api/v1/pde/projects/{project_id}/pages/from-image-stream` | 识图建页（SSE 流式）：请求体同上，`text/event-stream` 逐段推送阶段日志与最终结果 |

### 2.4 代码导出与本地同步

| Method | Path | 请求体 / 响应摘要 |
| :--- | :--- | :--- |
| `POST` | `/api/v1/pde/export-frontend-zip` | 请求体 `{files: {路径: 内容}, archiveName?}`；返回 `application/zip` 附件下载 |
| `POST` | `/api/v1/pde/sync-to-local` | 请求体 `{targetDir, safeFiles, logicStubs, saveBackupZip?}`；安全同步生成代码到本地目录：覆盖 `safeFiles`（跳过 `*.logic.ts`）、`logicStubs` 仅首次落盘，可选归档备份 Zip；返回 `{targetRoot, updatedCount, createdLogicCount, skippedLogicCount, archivePath, ...}` |

### 2.5 项目字典（002c）

| Method | Path | 请求体 / 响应摘要 |
| :--- | :--- | :--- |
| `GET` | `/api/v1/pde/projects/{project_id}/dicts` | 项目字典列表（含 `options`，供前端字段绑定 `dictCode`） |
| `PUT` | `/api/v1/pde/projects/{project_id}/dicts/{dict_code}` | 请求体 `{dict_name, description?, options[]}`；创建或更新字典并返回最新字典对象 |
| `DELETE` | `/api/v1/pde/projects/{project_id}/dicts/{dict_code}` | 删除字典，返回 `{deleted: true}`；不存在 404 |

### 2.6 SQL 表结构与关系（004a）

| Method | Path | 请求体 / 响应摘要 |
| :--- | :--- | :--- |
| `GET` | `/api/v1/pde/projects/{project_id}/models` | 读取项目 SQL 表库与关系（`{tables: [], relations: []}`）；无记录返回空结构 |
| `PUT` | `/api/v1/pde/projects/{project_id}/models` | 全量保存请求体 `{tables: [], relations: []}`，返回最新对象 |

### 2.7 Code-to-Schema 反向同步（008a1）

| Method | Path | 请求体 / 响应摘要 |
| :--- | :--- | :--- |
| `POST` | `/api/v1/pde/reverse-sync-from-local` | 请求体 `{target_dir}`；只读扫描本地工程（递归跳过 `node_modules`/`.venv`/`.git`/`dist`/`_pde_exports`，service 扫描额外跳过 `generated/`）：提取含 `meta.pageId` 的 `*.schema.json`、`*.logic.ts` 手写 Hook（导出的 `use*Logic` 与 `const onXxx`/`function onXxx`，排除通用钩子 `onFieldChange`）与 `*_service.py` 子类自定义方法（排除 `before_create`/`before_update`）；返回 `{target_root, hooks: [{name, source_file, kind, signature}], schemas: [{page_id, page_name, source_file, schema_json}], warnings: []}`；损坏文件记入 `warnings` 不中断；目录不存在 `400`，`readonly` 角色 `403`；扫描全程只读，绝不修改目标目录 |

### 2.8 项目级 Multi-Step AI 规划器（009a1）

| Method | Path | 请求体 / 响应摘要 |
| :--- | :--- | :--- |
| `POST` | `/api/v1/pde/projects/{project_id}/ai-plan-module` | 一句话生成完整业务模块规划草案（SSE 流式，`text/event-stream`）：请求体 `{prompt(2~2000 字), module_slug?}`；依次推送 `event: step`（`1/4 规划表结构与关系`、`2/4 规划项目字典`、`3/4 规划父子页面与审批流`、`4/4 规划草案组装完成`）与 `event: result`（完整 `AiModulePlanBundle`：`{module_name, summary, source: "llm"/"fallback", tables[], relations[], dicts[], pages[]}`）；无有效 `LLM_API_KEY` 时走离线确定性兜底（1 主表 + 1 张 1:N 明细子表 + 1 条 `1:N` 关系 + 1 套审批状态字典 + admin/form/flow 三页面，admin 页已设 `boundWorkflowPageId`），LLM 输出解析失败自动降级兜底；`readonly` 角色 `403`；规划阶段不写库，由前端确认弹窗勾选后按需落库 |

## 3. 错误响应约定

- 鉴权失败：`401`；`readonly` 角色执行写操作：`403`；资源不存在：`404`（`{detail: "..."}`）；请求体校验失败：`422`。
