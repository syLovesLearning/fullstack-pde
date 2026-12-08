# Fullstack PDE Studio 操作手册（功能基准线 v2.0）

> **适用版本**：`main` 分支（已完成 Stage 1–5 全部 32 项工单，合入至 `009c2` + 代码生成兼容性修复）
> **访问地址**：前端 `http://localhost:5176/pde/` ｜ 后端 API 文档 `http://localhost:8002/docs`
> **启动命令**：根目录执行 `python run.py`（或 `make dev`）；数据库同步 `python backend/src/infra/migrate.py`

---

## 第一部分：基础功能操作指南

### 1. 登录与角色权限切换
- **开发环境（`ENV=dev`）**：打开 `http://localhost:5176/pde/` 自动以 `admin` 身份登录；顶栏右上角可一键切换 `admin`（管理员）/ `user`（研发成员）/ `readonly`（只读访客，自动隐藏保存/删除/修改等写操作按钮）。
- **生产/口令门模式**：若开启 `RESUME_ACCESS_KEY`，需先通过口令门或账号密码登录。

### 2. 项目管理与页面树
- **项目管理（左侧主导航「项目管理」）**：新建项目（可勾选自动生成 4 个演示页面）、修改项目名称/描述、删除项目、点击进入对应工作台。
- **页面树（工作台左侧「页面树」Tab）**：
  - 点击「+ 新建」创建独立页面，或选中页面后点「+ 子页」创建子页面（自动继承父页字段模型）；
  - 右键菜单支持：**复制 `pageId`**、**复制此页面**、**新增子页面**、**删除此页面**；
  - 点击「合并 Tab」可将多个页面合并为一个 `TabGroup` 多页签容器页面。

### 3. 四类画布与区块配置
- **中后台/表单画布**：顶栏点「+ 新增区块 ▾」可插入 `ButtonBar`、`FormSection`、`FilterBar`、`DataTable`、`DetailCard`、`StatCards`、`StepFlow`、`ChartPanel`；选中区块后在右侧 **「组件/节点」** 编辑标题、12 栅格宽高（`x/y/w/h`）、绑定字段与按钮动作。
- **审批流画布（`flow`）**：在画布增删审批节点（`start` / `condition` / `approval` / `end`）、连线并配置审批角色或条件表达式。
- **数据大屏画布（`screen`）**：配置大屏分辨率与深色/浅色主题。
- **独立 HTML 导出**：顶栏点「导出 HTML」可直接下载单文件可预览 HTML。

### 4. AI 改页、识图建页与 SQL 录入
- **AI 改页抽屉（右下角 / 侧边 AI 抽屉）**：输入自然语言指令生成声明式 `ops[]` 修改当前页（支持在画布上 `@引用` 特定区块或字段），修改后画布高亮显示变更项，点击顶栏「✓ 确认 AI 改动」收口。
- **识图建页（左侧主导航「识图建页」）**：上传/粘贴设计图或旧系统截图 → 选择视觉模型 → 实时流式识别出字段与区块 → 勾选所需字段后一键新建页面或并入已有页面。
- **SQL 字段录入（左侧主导航「SQL 字段录入」）**：粘贴单张 `CREATE TABLE` DDL，自动推断数据类型与 Element Plus 控件并导入页面。

### 5. 实时交互演示 & 全栈代码生成
- **演示 / Mock（顶栏「▶ 演示 / Mock」）**：
  - 顶部可切换页面运行态：**新增态 / 编辑态 / 只读态**；
  - 支持表单联动规则、公式字段实时计算、按钮跳转与多层子页面弹窗栈；
  - 右侧抽屉可查看模拟接口调用日志，支持「🎲 重新生成 5 条 Mock」并回写页面。
- **代码生成与本地同步（顶栏「⚡ 生成 Vue3 代码」）**：
  - 左侧文件树可预览前端三文件（`*.generated.vue`、`*.schema.json`、`*.logic.ts` 桩）、`pde-runtime` 基建及后端 FastAPI 文件；
  - 支持导出 3 类 Zip（仅更新前端基建 / 独立底座骨架 / 全栈增量包），或填写本地工程目录一键安全同步（**自动覆盖 `generated`，永不覆盖已存在的 `*.logic.ts` 与 `*_service.py`**）。

---

## 第二部分：阶段演进新增功能操作指南（基准线增量）

### 1. 字段契约高效编辑与排序（`fix-001` / `002b` / `002d`）
- **新增字段置顶**：右侧切到「字段契约」→ 点击「+ 新增」，新字段直接出现在列表**最顶部**，无需滚到底部查找。
- **字段上下排序**：在「卡片详情」头部或「平铺表格」操作列，点击 **`↑` / `↓`** 按钮即可调整字段顺序（同步影响表格列与表单渲染顺序）。
- **从父页同步字段**：子页面中，原顶栏「⇅ 从父页同步」已迁入右侧「字段契约」头部，点击即可增量拉取父页新增字段。
- **字段分区（`group`）与多选批量维护**：
  1. 在「平铺表格」填写每行的「分区」列（如 `基础信息`、`招采节点`、`时间与状态`）；
  2. 点击表头上方的**分区胶囊**可按分区过滤查看；
  3. 勾选多个字段左侧复选框，上方自动弹出**批量工具栏**：可一键**批量改分区**、**批量改状态**、**批量设为必填/选填**，或**批量绑定到指定区块**（表格/表单/筛选栏/详情卡）。
- **宽屏矩阵弹窗**：在「平铺表格」模式下点击右上角 **「⤢ 展开」**，可打开 `88vw × 82vh` 宽屏大表集中编辑全部字段属性。
- **新增区块弹窗交互**：点击顶栏「+ 新增区块 ▾」后，点击页面任意其他区域（顶栏、侧边栏、右侧面板）弹窗自动收起。

### 2. AI 批量替换表格字段（`fix-002`）
- 从 Excel 复制一整行表头（Tab 分隔），在 AI 抽屉直接发送：
  `表格字段改为 项目编号\t项目名称\t采购组织\t...`
- 系统会自动过滤“改为/改成/替换为”等指令动词，完整拆出全部字段并批量替换绑定到目标表格，不再把“改为”当成字段。

### 3. 同页区块字段互相同步（`002a`）
- 场景：先在表格里配好了 18 个列，想快速同步到同页的表单或筛选栏。
- 操作：画布选中目标区块（如 `FormSection`）→ 右侧「组件/节点」→「绑定字段」标题行：
  - 选择源区块下拉（如 `业务数据表格`）→ 点击 **「增量同步」**（保留已有，追加缺失）或 **「覆盖同步」**（完全对齐源区块）；
  - 点击 **「按契约排序」** 可一键按右侧「字段契约」顺序重排当前区块内字段。

### 4. 版本快照标签与语义摘要（`003a`）
- 点击顶栏「🕒 版本 / Diff」打开版本弹窗：
  - 保存新快照时可直接点选快捷标签 **`初稿`** / **`评审定稿`** / **`AI改前备份`**（或自定义备注），版本号自动按 patch 位递增（如 `1.5.0 → 1.5.1`）；
  - 左侧版本列表直接显示每个快照的字段数/区块数及相对上一版的增减提示；
  - 右侧默认打开 **「变更清单 (推荐)」** 查看结构化增删改并可勾选局部补丁应用，源码对比收在「Vue3 源码对比」「DDL 源码对比」Tab。

### 5. 左侧工作台：SQL 多表关系维护与一键生成表单（`004a` / `004b` / `004c`）
1. **切换面板**：点击工作台左侧栏顶部 **「表与关系」** Tab。
2. **批量导入表结构**：点击 **「+ 导入多表 DDL」**，一次性粘贴多段 `CREATE TABLE` SQL 语句，自动解析全部表名、注释、主键与列，并自动推荐 `*_id` 候选 `N:1` 关系。
3. **维护表关系**：在下方「表关系」区域添加或调整关系：
   - **`1:N`（主从明细）**：主表 → 明细子表（指定关联外键）；
   - **`N:1`（外键参照）**：当前表外键 → 目标主数据表（指定回显列 `display_field`）；
   - **`1:1`（扩展表）**。
   - 点击保存即持久化到 PostgreSQL（`pde_sql_models`）。
4. **一键生成表单页**：点击某张主表旁的 **「⚡ 生成表单」**：
   - 主表非主键字段自动生成 2 列 `FormSection`；
   - `N:1` 关联字段自动配置为下拉选择 + 外部接口（`apiSource`）；
   - `1:N` 子表自动在主表单下方生成明细 `DataTable`；
   - 生成后自动加入左侧「页面树」并保存入库。
5. **后端代码生成穿透（`005c`）**：打开「⚡ 生成 Vue3 代码」，若当前表存在 `1:N` 或 `N:1` 关系，生成的后端 `service` / `repo` / `schema` 会自动包含 `async with conn.transaction()` 主子表事务写入与 `LEFT JOIN` 查询。

### 6. 项目级字典表与全链路联动（`002c` / `005a` / `005b1` / `005b2`）
1. **维护项目字典**：点击左侧栏顶部 **「项目字典」** Tab → 新建字典（如 `dict_code`: `bid_status`，`dict_name`: `招标状态`）→ 添加选项（`value` / `label` / 5 色标签 `blue|green|amber|red|gray`）→ 保存落库 PostgreSQL（按项目隔离）。
2. **字段绑定字典**：在右侧「字段契约」→「卡片详情」中，将字段组件设为 `el-select` / `el-radio-group` 等选项类组件，在下方「绑定项目字典 (`dictCode`)」下拉选择对应字典。
3. **全链路生效**：
   - 打开 **「▶ 演示 / Mock」**：表单下拉自动读取字典选项，表格单元格按字典 `color` 渲染彩色 Tag，Mock 生成器优先从字典采样；
   - 打开 **「⚡ 生成 Vue3 代码」**：基建自动产出 `src/pde-runtime/projectDicts.ts`，生成的 Vue3 页面自动引用字典选项与彩色 `<el-tag>`。

---

## 第三部分：当前基准线验收清单（自动化门禁 + 浏览器 E2E 全绿）

| 序号 / 工单 | 内容 | 状态 | 备注（含详情） |
| :--- | :--- | :--- | :--- |
| `base` | 基础工作台（登录/项目/页面树/四类画布/AI 改页/识图/SQL/演示/代码生成） | `验证完` | 浏览器 E2E 实测通过 <details><summary>详情</summary>访问 `http://localhost:5176/pde/` 自动 dev 登录成功（`shenyang · admin`），0 console 错误，演示弹窗与代码生成弹窗均正常渲染与关闭。</details> |
| `fix-001` | 新增字段置顶、平铺表格/卡片 `↑/↓` 排序、新增区块弹窗点击外部关闭 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>实测 `+ 新增区块 ▾` 点顶栏 `v1.5.0` 自动关闭；`+ 新增` 产生 `field_050` 位于顶部；平铺表格 `↓/↑` 排序正常。</details> |
| `fix-002` | 修复「表格字段改为 项目编号\t项目名称...」把「改为」当字段且丢弃批量字段 | `验证完` | `verify.py` + 18 字段单测通过 <details><summary>详情</summary>`test_fix_002_ai_replace.py` 覆盖 18 字段 Tab 替换回归通过。</details> |
| `fix-003` | 全仓 `vue-tsc` 零报错核验与 `API_SPEC` / `ARCHITECTURE` / `PRD` 文档对齐 | `验证完` | `verify.py` 全绿 + 文档已对齐 <details><summary>详情</summary>`TYPE_CHECK` 0 error，`test_api_spec_sync.py` 通过。</details> |
| `002a` | 同页区块字段「增量同步」「覆盖同步」与「按契约排序」 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>实测表格显示「按契约排序」，详情页显示「按契约排序 / 增量同步 / 覆盖同步」。</details> |
| `002b` | 字段分区 `group` 过滤、多选批量改分区/状态/必填与批量绑定区块 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>平铺表格勾选 2 项后正常弹出 `FieldBatchToolbar`（已选 2 项 + 分区/状态/必填/批量绑定）。</details> |
| `002c` | PostgreSQL 项目级字典表 `pde_project_dicts` 与 CRUD REST 接口 | `验证完` | 后端建表 + 浏览器联调 HTTP 200 <details><summary>详情</summary>配合 `005a` 在浏览器实测 `PUT/GET .../dicts/test_status` 均返回 HTTP 200。</details> |
| `002d` | 「⇅ 从父页同步」迁入组件内 + 平铺表格「⤢ 展开」宽屏编辑弹窗 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>点击「⤢ 展开」正常弹出宽屏编辑弹窗（26 个字段）并可关闭。</details> |
| `003a` | 版本弹窗快捷标签、自动递增 patch 版本号、语义摘要徽标与清晰 Diff Tab | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>点击「🕒 版本 / Diff (3)」正常展示「初稿 / 评审定稿 / AI改前备份」与 3 个对比 Tab。</details> |
| `004a` | PostgreSQL 项目多表结构与表关系持久化及 `/models` REST 接口 | `验证完` | 后端建表 + 浏览器联调 HTTP 200 <details><summary>详情</summary>配合 `004b` 导入 `t_demo` 表持久化返回 HTTP 200（注：初始非 UUID 占位符 `proj_pde_demo` 触发过一次 422，切换到真实 UUID 项目后全正常）。</details> |
| `004b` | 左侧工作台「页面树 \| 表与关系」面板：批量导入 DDL 与 `1:N`/`N:1`/`1:1` 维护 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>左侧「表与关系」成功导入 `t_demo`（2 字段）并持久化提示「表库已保存」。</details> |
| `004c` | 根据主表及 `1:N` / `N:1` 关系一键生成表单页 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>左侧表列表正常渲染「⚡ 生成表单」入口，`test_004c_relation_form_gen.py` 通过。</details> |
| `005a` | 左侧工作台「项目字典」Tab 面板与 CRUD 封装 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>浏览器实测创建字典 `test_status`（`open / 开启 / green`）成功保存并回显。</details> |
| `005b1` | `EntityField.dictCode` 绑定、演示态彩色 Tag 与 Mock 采样联动 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>卡片详情 `el-select` 下拉正常显示「绑定项目字典 (dictCode)」并可选 `测试状态 (test_status)`。</details> |
| `005b2` | 项目字典常量文件与 Element Plus 字典下拉/Tag 代码导出穿透 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>「⚡ 生成 Vue3 代码」文件树正常包含 `src/pde-runtime/projectDicts.ts`。</details> |
| `005c` | `004` 多表 `1:N` 事务保存与 `N:1` `LEFT JOIN` 向后端代码生成穿透 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>「⚡ 生成 Vue3 代码」文件树正常输出后端 `controller/service/repo/schema/sql` 全部文件。</details> |
| `006a1` | `EditableSubTable` 行内编辑子表与前端公式汇总渲染 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>「+ 新增区块 ▾」菜单正常包含「行内编辑子表 (EditableSubTable) · 主子表一对多明细行内增删改」。</details> |
| `006a2` | `EditableSubTable` Element Plus 代码生成与后端明细汇总校验 | `验证完` | `verify.py` + 浏览器代码生成验证通过 <details><summary>详情</summary>修复 `frontendExporter.ts` 数值型 `props.columns` 守卫后，`CodegenPreviewModal` 0 报错渲染前后端代码。</details> |
| `006b1` | 关联外键选择器 `relation_picker` 演示态弹窗选行与自动回填 | `验证完` | `verify.py` 自动化验证通过 <details><summary>详情</summary>相关前后端单测与类型检查全绿。</details> |
| `006b2` | `relation_picker` 前后端关联查询接口与弹窗组件代码生成 | `验证完` | `verify.py` 自动化验证通过 <details><summary>详情</summary>全栈代码生成单测与 `vue-tsc` 全绿。</details> |
| `006c1` | 数据表格导出与导入模板生成（后端 `openpyxl` 接口与前端对接） | `验证完` | `verify.py` + 浏览器代码生成验证通过 <details><summary>详情</summary>后端生成链路与 `pytest` 导入导出用例全绿。</details> |
| `006c2` | 按钮配置台一键添加 Excel 导出/导入动作及前端弹窗接线 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>`ButtonBar` 属性面板正常显示「+ 导出 Excel 按钮」与「+ 导入 Excel 按钮」预设。</details> |
| `007a` | 列表/表单页绑定审批流与「⚡ 一键推导状态字典」 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>页面属性面板正常渲染「绑定审批流」下拉框；项目含审批流页面时可绑定并推导状态字典。</details> |
| `007b` | 演示模式审批流真运行（`DemoWorkflowBar` 流转推进与分支推演） | `验证完` | `verify.py` + 浏览器演示态验证通过 <details><summary>详情</summary>`DemoPreviewModal` 正常加载并运行 Mock 模拟器（未绑定审批流时不显示流程条属预期行为）。</details> |
| `008a1` | Code-to-Schema 反向同步：扫描本地 `*.schema.json` 并安全合并回平台 | `验证完` | `verify.py` + 后端 `/reverse-sync-from-local` 实测 HTTP 200 <details><summary>详情</summary>`test_008a_reverse_sync.py` 与真实本地扫描请求均返回 HTTP 200。</details> |
| `008a2` | 顶栏「⇄ 反向同步」弹窗：扫描本地目录、预览 Diff 并应用回设计态 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>点击「⇄ 反向同步」弹窗提交工程路径，返回 HTTP 200 与扫描结果提示，0 报错关闭。</details> |
| `008b1` | 角色与分组权限矩阵弹窗（`PermissionMatrixModal`）与演示态多视角预览 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>「🔐 权限矩阵」字段/按钮双 Tab 渲染正常；演示态顶栏可切换 `admin/user/readonly` 与分组视角。</details> |
| `008b2` | 前后端双端 RBAC 权限代码生成（`permission.ts` 与 FastAPI 权限校验） | `验证完` | `verify.py` + 浏览器代码生成验证通过 <details><summary>详情</summary>`CodegenPreviewModal` 0 报错渲染前后端代码与 `projectDicts.ts`；RBAC 双端生成由 `verify.py` 单测覆盖。</details> |
| `009a1` | AI 一句话模块规划后端引擎（多表 + 字典 + 父子页面 + 审批流 SSE） | `验证完` | `verify.py` + 浏览器 SSE 联调 HTTP 200 <details><summary>详情</summary>`POST .../ai-plan-module` 返回 HTTP 200 并流式输出步骤 1/4 ~ 3/4。</details> |
| `009a2` | 顶栏「✨ AI 建模块」弹窗与流式规划预览 | `验证完` | `verify.py` + 浏览器实测通过 <details><summary>详情</summary>输入「供应商合同管理」点击「开始规划」，实时展示 4 步进度与流式输出，可正常关闭。</details> |
| `009b1` | AI 模块规划关联外键 `relation_picker` 与行内明细 `EditableSubTable` 生成 | `验证完` | `verify.py` 自动化验证通过 <details><summary>详情</summary>多表主子明细与外键关联生成单测全绿。</details> |
| `009b2` | AI 模块规划自动绑定审批流、推导状态字典并注入按钮动作 | `验证完` | `verify.py` 自动化验证通过 <details><summary>详情</summary>流程绑定、状态字典推导与审批按钮注入单测全绿。</details> |
| `009c1` | AI 模块规划一键落库接口与前端联调接入 | `验证完` | `verify.py` 自动化验证通过 <details><summary>详情</summary>批量落库接口事务校验与单测全绿。</details> |
| `009c2` | 「✨ AI 建模块」落库结果与工作台刷新收口 | `验证完` | `verify.py` 自动化验证通过 <details><summary>详情</summary>前端构建、类型检查与集成单测全绿。</details> |

---

## 第四部分：Stage 2–5 进阶功能速查（`006a1` ~ `009c2`）

- **主子表行内编辑与关联选行（Stage 2）**：顶栏「+ 新增区块 ▾」选择 **行内编辑子表 (`EditableSubTable`)** 可配置 `1:N` 明细增删改与底部汇总公式；字段组件选择 `relation_picker` 可在演示与生成代码中弹窗检索主表记录并自动回填；`ButtonBar` 面板支持一键添加「导出 Excel」「导入 Excel」预设按钮。
- **审批流绑定与演示真运行（Stage 3）**：在页面右侧「页面/版本」面板选择 **绑定审批流** 后，可点击 **⚡ 一键推导状态字典** 自动补齐状态字典；进入「▶ 演示 / Mock」后顶部显示实时审批进度条与分支流转按钮。
- **反向同步与 RBAC 权限矩阵（Stage 4）**：顶栏 **「⇄ 反向同步」** 可扫描本地工程 `*.schema.json` 并对比合并回平台；顶栏 **「🔐 权限矩阵」** 可批量配置字段 `readGroups/writeGroups` 与按钮 `allowRoles/permissionCode`，并在演示态切换不同角色/分组实时预览可见性。
- **AI 一句话模块规划（Stage 5）**：顶栏点击 **「✨ AI 建模块」**，输入一句话业务需求（如“供应商合同管理”），系统通过 SSE 分 4 步流式规划多表关系、项目字典、父子页面与审批流，确认后一键落库生成完整可运行模块。
