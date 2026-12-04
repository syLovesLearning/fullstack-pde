# API_SPEC.md — 前后端唯一接口契约

> 所有路径在生产环境通过 Nginx 挂载于 `/pde/api/...` 并反代至后端 `127.0.0.1:8002/api/...`。

## 1. 健康检查与鉴权 (`/api/v1/auth`)

| Method | Path | 说明 |
| :--- | :--- | :--- |
| `GET` | `/health` | 服务健康检查，返回 `{"status": "ok"}` |
| `GET` | `/api/v1/auth/mode` | 返回 `{"env": "dev"\|"prod", "require_passcode": bool}` |
| `POST` | `/api/v1/auth/dev-login` | 仅 `ENV=dev` 可用，一键签发指定角色开发 Token |
| `POST` | `/api/v1/auth/passcode-login` | 口令门登录（校验 `RESUME_ACCESS_KEY`） |
| `POST` | `/api/v1/auth/register` | 注册新用户（禁止注册 `admin`） |
| `POST` | `/api/v1/auth/login` | 账号密码登录 |
| `GET` | `/api/v1/auth/me` | 获取当前登录用户信息（需 Bearer Token） |

## 2. PDE 项目、页面、版本快照与 AI Patch (`/api/v1/pde`)

所有接口均需 `Authorization: Bearer <token>`。

| Method | Path | 说明 |
| :--- | :--- | :--- |
| `GET` | `/api/v1/pde/projects` | 获取项目列表（首次为空时自动初始化默认演示项目与 4 个示例页面） |
| `POST` | `/api/v1/pde/projects` | 新建 PDE 项目（可选 `seed_default_pages: true`） |
| `PUT` | `/api/v1/pde/projects/{project_id}` | 更新项目名称与描述 |
| `DELETE` | `/api/v1/pde/projects/{project_id}` | 删除项目及级联页面与版本快照 |
| `GET` | `/api/v1/pde/projects/{project_id}/pages` | 获取项目下全部页面列表（含完整 `schema_json`） |
| `POST` | `/api/v1/pde/projects/{project_id}/pages` | 在项目下新建页面并落库 |
| `PUT` | `/api/v1/pde/projects/{project_id}/pages/{page_id}` | 保存/覆盖单个页面 `PdeSchema` JSON |
| `DELETE` | `/api/v1/pde/projects/{project_id}/pages/{page_id}` | 删除指定页面 |
| `GET` | `/api/v1/pde/projects/{project_id}/pages/{page_id}/versions` | 获取页面历史版本快照列表 |
| `POST` | `/api/v1/pde/projects/{project_id}/pages/{page_id}/versions` | 为当前页面创建版本快照 |
| `POST` | `/api/v1/pde/projects/{project_id}/pages/{page_id}/versions/{version_id}/rollback` | 回滚页面至指定历史快照 |
| `POST` | `/api/v1/pde/projects/{project_id}/pages/{page_id}/ai-modify` | 接收实时 `schema` + `selected_id` + `prompt`，裁剪后交由 LLM（或规则兜底）返回 `{mode, summary, patch_js, source}`，前端在无网 Web Worker 沙箱执行并校验 |
