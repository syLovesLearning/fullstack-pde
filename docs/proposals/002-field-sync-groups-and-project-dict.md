# 提案 002：同页区块字段迁移同步 + 字段分区维护与项目级字典表

- **状态**：Proposal（待拆分为 `002a` / `002b` / `002c` 任务单推进）
- **提出日期**：2026-12-07
- **对应需求**：用户需求第 6 条（表格字段迁移到表单 / 多部分同步）与第 7 条（字段特别多时分区维护 + 按项目维护字典表）

---

## 一、需求 6：表格字段迁移到表单 & 多部分同步

### 1.1 现状与痛点
- 目前 `entity.fields` 虽是页面内唯一字段池，但 `DataTable.props.columns`、`FormSection.props.formFields`、`FilterBar.props.fields`、`DetailCard.props.displayFields` 各自独立保存字段 key 数组；
- 跨页已有「⇅ 从父页同步字段」，但**同页内**把表格已配好的 18 个字段快速迁入表单（或筛选栏、详情卡）时，只能手动一个个勾选。

### 1.2 交互与能力设计
1. **区块绑定栏增加「从区块同步 ▾」**（落点：`frontend/src/components/panels/BlockConfigPanel.vue`）：
   - 当当前选中区块为 `FormSection` / `DataTable` / `FilterBar` / `DetailCard` 时，在「绑定字段」头部提供下拉同步源（列出同页其他已绑定字段的区块，如 `业务数据表格 (18)`）；
   - 提供两种同步模式：
     - **增量追加**（保留当前区块已有字段，追加源区块缺漏字段，不重复）；
     - **覆盖同步**（按源区块的字段列表与顺序完整覆盖）。
2. **字段排序联动 / 一键对齐**：
   - 在 `FormSection` / `DataTable` 绑定区提供「按字段契约顺序对齐」按钮，一键使区块内列/表单项顺序与 `entity.fields` 保持一致。
3. **跨区块单点真源**：
   - 保持字段定义（`label`、`type`、`uiComponent`、`required`、`dictCode`）全部集中在 `entity.fields`，任一处修改即刻同步表格列头、表单控件、筛选栏与代码生成器。

---

## 二、需求 7：字段分区统一维护 + 项目级字典表

### 2.1 核心痛点
当业务单据字段达到 20~50+ 个（如招采全流程：项目信息、发布审核、报名、投标、开评授标、保证金、时间节点）时：
1. 所有字段平铺成一条长列表，查找与批量调整极耗时；
2. 枚举选项（如 `项目状态`、`采购组织`、`供应商关系`）分散在各个页面字段 `uiProps.options` 中重复手填，改一个字典项要翻遍多个页面。

### 2.2 架构设计（两层治理）

#### 第一层：字段分区（`group`）与批量维护
1. **Schema 扩展（`frontend/src/types/pde.ts`）**：
   - `EntityField` 新增可选属性 `group?: string`（默认空或 `"基础信息"`，如 `"招采节点"`、`"时间记录"`、`"资金与保证金"`）。
2. **平铺表格分组 + 批量操作（`DomainModelPanel.vue` 拆分独立子组件）**：
   - 平铺表格支持**按 `group` 分区折叠/展开**，并支持顶部关键字/分区过滤；
   - 每行左侧增加多选复选框，选中多行后顶部出现 **批量工具栏**：
     - 批量设置「所属分区（group）」
     - 批量设置「状态（已确认 / 待接口 / 待确认 / 废弃）」
     - 批量设置「是否必填」或「UI 组件类型」
     - 一键将选中字段批量绑定到指定区块（`DataTable` / `FormSection` / `FilterBar`）。
3. **表单与代码生成联动**：
   - `FormSection` 在 `DemoPreviewModal.vue` 与 `frontendExporter.ts` 中支持按 `group` 自动渲染分组标题（`<el-divider>` / 分组卡片）。

#### 第二层：项目级字典表（PostgreSQL 持久化）
1. **数据库表设计（`scripts/init_db.sql` + `backend/src/repositories/pde_dict_repo.py`）**：
   ```sql
   CREATE TABLE IF NOT EXISTS pde_project_dicts (
     id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
     project_id UUID NOT NULL REFERENCES pde_projects(id) ON DELETE CASCADE,
     dict_code VARCHAR(80) NOT NULL,
     dict_name VARCHAR(120) NOT NULL,
     description TEXT NOT NULL DEFAULT '',
     options_json JSONB NOT NULL DEFAULT '[]'::jsonb, -- [{ "value": "...", "label": "...", "color": "blue|green|amber|red|gray" }]
     updated_by UUID,
     updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
     UNIQUE (project_id, dict_code)
   );
   ```
2. **后端 REST 接口（`backend/src/api/pde_dict.py`）**：
   - `GET /api/v1/pde/projects/{project_id}/dicts`：获取当前项目全部字典列表；
   - `PUT /api/v1/pde/projects/{project_id}/dicts/{dict_code}`：新增或覆盖单个字典（含 `options`）；
   - `DELETE /api/v1/pde/projects/{project_id}/dicts/{dict_code}`：删除字典。
3. **前端接入**：
   - 新增「项目字典表」管理抽屉/页签（挂载在项目管理或工作台顶栏），支持集中增删改字典及选项配色；
   - `EntityField` 新增可选 `dictCode?: string`（`FieldUiPropsEditor.vue` 下拉选择项目字典）；
   - 运行时（`AdminCanvas`、`DemoPreviewModal`、`frontendExporter`）当字段存在 `dictCode` 时，优先从项目字典表解析选项与徽标颜色，实现**一处改字典、全项目页面联动生效**。

---

## 三、建议拆单节奏（待确认后转 `Approved` 派给 ZCode）

| 建议微单 | 范围 | 预计改动 |
| :--- | :--- | :--- |
| **002a** | 需求 6：区块间「从区块同步 ▾」与按字段契约顺序对齐 | `BlockConfigPanel.vue` + 单测 |
| **002b** | 需求 7（上）：`EntityField.group` 分区展示、多选批量改分区/状态/必填与批量绑定区块 | `pde.ts` + 拆出 `FieldBatchToolbar.vue` + 单测 |
| **002c** | 需求 7（下）：`pde_project_dicts` 建表、后端字典 CRUD API + 前端项目字典管理与 `dictCode` 绑定 | `init_db.sql` + `pde_dict_repo/api` + 前端字典面板 + 单测 |
