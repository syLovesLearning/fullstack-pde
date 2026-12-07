---
depends_on: [fix-003]
allowed_files:
- frontend/src/api/pdeDictClient.ts
- frontend/src/components/ProjectDictsSidebar.vue
- frontend/src/components/PageMenuSidebar.vue
- backend/tests/test_005a_dict_sidebar.py
max_files: 4
---

# 005a：项目级字典管理前端面板（对接 002c 后端接口）

- **状态**：Approved  
- **分支**：`feat/005a-project-dict-sidebar`  
- **优先级**：P0

## 1. 背景与目标

`002c` 已实现 `pde_project_dicts` 表及 `GET/PUT/DELETE /api/v1/pde/projects/{project_id}/dicts[/{dict_code}]`，但工作台尚无前端维护入口。本单在左侧边栏新增「项目字典」Tab 面板，支持按项目隔离的字典 CRUD 与 5 色标签维护。

## 2. 精确改造契约

1. **新建 `frontend/src/api/pdeDictClient.ts`**（`<= 80` 行）：  
   - 导出类型：  
     - `export type DictOptionColor = 'blue' | 'green' | 'amber' | 'red' | 'gray'`  
     - `export interface ProjectDictOption { value: string; label: string; color: DictOptionColor }`  
     - `export interface ProjectDictItem { id?: string; project_id?: string; dict_code: string; dict_name: string; description: string; options: ProjectDictOption[]; updated_at?: string }`  
   - 导出函数（复用 `apiRequest` from `./client`）：  
     - `listProjectDicts(token: string, projectId: string): Promise<ProjectDictItem[]>` -> `GET /api/v1/pde/projects/${projectId}/dicts`  
     - `upsertProjectDict(token: string, projectId: string, dictCode: string, payload: { dict_name: string; description: string; options: ProjectDictOption[] }): Promise<ProjectDictItem>` -> `PUT /api/v1/pde/projects/${projectId}/dicts/${encodeURIComponent(dictCode)}`  
     - `deleteProjectDict(token: string, projectId: string, dictCode: string): Promise<{ deleted: boolean }>` -> `DELETE /api/v1/pde/projects/${projectId}/dicts/${encodeURIComponent(dictCode)}`  
2. **新建 `frontend/src/components/ProjectDictsSidebar.vue`**（`<= 200` 行，严格控行数，样式对齐 `SqlModelsSidebar.vue` 暗色侧栏）：  
   - `props`: `{ token: string; projectId: string; role: string }`  
   - `emits`: `(e: 'dicts-updated', dicts: ProjectDictItem[]): void`  
   - 行为：`onMounted` 与 `watch(() => props.projectId)` 自动调用 `listProjectDicts` 并 `emit('dicts-updated', dicts.value)`；展示字典列表（点击展开查看 `options` 及颜色小圆点）；`role !== 'readonly'` 时提供「+ 新建字典」、行内「编辑」与「删除」按钮；弹窗内支持编辑 `dict_code`（编辑态禁用修改 `dict_code`）、`dict_name`、`description` 及动态增删 `options`（`value` / `label` / `color` 5 色下拉）；保存/删除后重新拉取并触发 `dicts-updated`。  
3. **修改 `frontend/src/components/PageMenuSidebar.vue`**（仅做最小薄接入）：  
   - `sideTab` 类型扩展为 `ref<'pages' | 'models' | 'dicts'>('pages')`；  
   - `.side-tabs` 改为 `grid-template-columns: repeat(3, 1fr)`，新增按钮「项目字典」；  
   - `sideTab === 'dicts'` 时渲染 `<ProjectDictsSidebar :token="token || ''" :project-id="projectId" :role="role || 'user'" class="models-fill" @dicts-updated="$emit('dicts-updated', $event)" />`（无 `projectId` 时显示提示），并补齐 `defineEmits` 中的 `dicts-updated`。  
4. **新建 `backend/tests/test_005a_dict_sidebar.py`**（`<= 140` 行）：覆盖前端契约静态校验与后端字典 API 隔离/权限校验。

## 3. 严禁触碰的红线

- 严禁修改 `backend/src/api/pde_dict.py`、`backend/src/repositories/pde_dict_repo.py`、`frontend/src/api/pdeClient.ts`、`frontend/src/components/SqlModelsSidebar.vue`。

## 4. 验收考卷（必须落为 pytest）

- `TC-01`：`frontend/src/api/pdeDictClient.ts` 与 `frontend/src/components/ProjectDictsSidebar.vue` 存在且行数均 `<= 200` 行，导出了 `listProjectDicts`、`upsertProjectDict`、`deleteProjectDict`。  
- `TC-02`：`PageMenuSidebar.vue` 已挂载 `ProjectDictsSidebar` 并透传 `dicts-updated` 事件；`ProjectDictsSidebar.vue` 包含 `readonly` 权限判断。  
- `TC-03`：使用 FastAPI `TestClient` \+ 轻量 Mock `PdeDictRepo` 验证 `GET/PUT/DELETE /api/v1/pde/projects/{project_id}/dicts` 按 `project_id` 隔离，且 `readonly` 角色调用 `PUT`/`DELETE` 返回 `403`。

严格按 `AGENTS.md` 执行 `005a`（禁止调用 `TodoWrite` 与单独探测类 `Bash`，读/写尽量并发）：

1. 并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/005a-project-dict-sidebar.md`、`frontend/src/components/PageMenuSidebar.vue`、`frontend/src/components/SqlModelsSidebar.vue`、`backend/src/api/pde_dict.py`，切出分支 `feat/005a-project-dict-sidebar`。  
2. 并发新建 `frontend/src/api/pdeDictClient.ts`、`frontend/src/components/ProjectDictsSidebar.vue`（严格 `<= 200` 行）、修改 `frontend/src/components/PageMenuSidebar.vue`、新建 `backend/tests/test_005a_dict_sidebar.py` 落实 `TC-01 ~ TC-03`。  
3. 直接运行 `python scripts/verify.py`；同一报错最多自修 2 轮，第 2 轮仍失败立即写 `STATUS: ESCALATE_TO_LARGE_MODEL`。  
4. 写入 `.agent-bus/execution_report.md`（顶部仅含 `STATUS: PASS`、`FAILED_GATES: []`、`CHANGED_FILES: [...]`），运行 `python pack_review.py`，最后将本任务单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。