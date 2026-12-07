---
ticket: "fix-001"
depends_on: []
allowed_files:
  - frontend/src/components/panels/DomainModelPanel.vue
  - frontend/src/views/PdeStudioView.vue
  - backend/tests/test_fix_001_studio_ux.py
max_files: 3
---
# fix-001-studio-ux-and-field-order

- **状态**：InReview
- **提出日期**：2026-12-07
- **责任分工**：规约 / 考卷 / Review = Gemini ｜ 编码 / 单测 / `verify.py` = ZCode

<!-- ZCODE_PROMPT_START -->
请严格按 `AGENTS.md` 执行 `fix-001-studio-ux-and-field-order`（禁止调用 `TodoWrite`；禁止单独探测类 `Bash`，读写尽量并发）：
1. 【第 1 轮并发读取 + 切分支】并发读取 `AGENTS.md`、`docs/CODE_INDEX.md`、`docs/PITFALLS.md`、`docs/backlog/fix-001-studio-ux-and-field-order.md`、`frontend/src/components/panels/DomainModelPanel.vue`、`frontend/src/views/PdeStudioView.vue`，并从 `main` 切出 `fix/fix-001-studio-ux-and-field-order`。
2. 【第 2 轮并发改码 + 写考卷】严格按第 2~3 节契约修改 `DomainModelPanel.vue`、`PdeStudioView.vue`，并新增 `backend/tests/test_fix_001_studio_ux.py` 覆盖 `TC-01 ~ TC-03`。
3. 【第 3 轮一次门禁】直接运行 `python scripts/verify.py`（同一报错最多自修 2 轮）。
4. 【第 4 轮收口】先写入 `.agent-bus/execution_report.md` 并运行 `python pack_review.py`，最后再将本单状态改为 `InReview` 并运行 `python scripts/poll_task.py --unlock`（严禁 `git push` 或合并 `main`）。
<!-- ZCODE_PROMPT_END -->

## 1. 目标与背景（Why）
修复工作台日常建模中的 3 个高频体验问题：
1. 字段契约点「+ 新增」时新字段插在列表末尾，字段多时需滚到底部；改为置顶插入。
2. 字段契约「卡片详情」与「平铺表格」均缺少字段上下排序操作；补齐 `↑ / ↓` 排序按钮。
3. 「+ 新增区块 ▾」弹出层仅在中间画布绑定了关闭事件，点击顶栏、左侧页面树或右侧属性栏时弹出层不消失；改为点击任意外部区域自动收起。

## 2. 精确契约与修改指南

### 2.1 修改 `frontend/src/components/panels/DomainModelPanel.vue`
- **新增字段置顶**：将 `addField` 中的 `props.entity?.fields.push(...)` 改为 `props.entity?.fields.unshift(...)`。
- **上下排序**：新增方法 `moveField(idx: number, delta: -1 | 1)`：
  - 边界检查：`const next = idx + delta; if (!props.entity || next < 0 || next >= props.entity.fields.length) return;`
  - 交换 `fields[idx]` 与 `fields[next]`（`const arr = props.entity.fields; [arr[idx], arr[next]] = [arr[next], arr[idx]];`）。
- **UI 入口**（仅当 `grp.isCurrent` 时显示）：
  - **平铺表格**（`viewMode === 'table'`）：在每行操作列（`✕` 按钮旁）增加 `↑`（`:disabled="idx === 0"`，`@click="moveField(idx, -1)"`）与 `↓`（`:disabled="idx === grp.fields.length - 1"`，`@click="moveField(idx, 1)"`）按钮。
  - **卡片详情**（`viewMode === 'card'`）：在 `.f-ops` 中（`☆` / `✕` 旁）增加同样的 `↑` 与 `↓` 排序按钮。

### 2.2 修改 `frontend/src/views/PdeStudioView.vue`
- 给「+ 新增区块 ▾」按钮加上 `@click.stop="showBlockPicker = !showBlockPicker"`。
- 给 `.dropdown-wrap`（或弹出层 `.picker-menu`）加上 `@click.stop`，并在最外层 `.pde-studio` 根节点绑定 `@click="showBlockPicker = false"`（或使用 `window`/`document` click 监听并在 `onUnmounted` 清理），确保点击顶栏、侧边栏、右侧面板等任何非菜单区域均立即关闭 `showBlockPicker`。

## 3. 允许修改文件与红线
- **允许新增**：`backend/tests/test_fix_001_studio_ux.py`
- **允许修改**：`frontend/src/components/panels/DomainModelPanel.vue`、`frontend/src/views/PdeStudioView.vue`
- **严禁触碰**：`backend/src/`、历史测试、`frontend/src/App.vue`；严禁启动本地开发服务器；严禁 `git push` 或合并 `main`。

## 4. 不可篡改考卷（`backend/tests/test_fix_001_studio_ux.py`）
| 用例 | 场景 | 预期结果 |
| :--- | :--- | :--- |
| TC-01 | 检查 `DomainModelPanel.vue` `addField` | 使用 `unshift` 将新增字段放在最前面 |
| TC-02 | 检查 `DomainModelPanel.vue` 字段排序 | 定义 `moveField` 并在平铺表格与卡片视图中均渲染上下排序按钮 |
| TC-03 | 检查 `PdeStudioView.vue` 新增区块弹出层 | 按钮/菜单使用 `.stop` 防冒泡，且最外层容器或全局点击可关闭 `showBlockPicker` |
