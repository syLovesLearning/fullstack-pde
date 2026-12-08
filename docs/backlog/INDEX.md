# BACKLOG INDEX — 任务单与缺陷修订单总览

> 命名规范：新功能单 `0xx-kebab-name.md`；契约/跨模块缺陷单 `fix-0xx-short-name.md`。

| 文件 | 状态 | 标题摘要 |
| :--- | :--- | :--- |
| `fix-001-studio-ux-and-field-order.md` | Done | fix-001-studio-ux-and-field-order（新增字段置顶、平铺表格/卡片上下排序、新增区块弹窗点击外部关闭） |
| `fix-002-ai-replace-fields-fallback.md` | Done | fix-002-ai-replace-fields-fallback（修复“表格字段改为 ...”把“改为”当字段且丢弃 Tab 批量字段） |
| `002a-block-field-sync.md` | Done | 002a-block-field-sync（同页区块字段增量/覆盖同步与按契约排序对齐） |
| `002b-field-groups-and-batch-edit.md` | Done | 002b-field-groups-and-batch-edit（字段分区 group 过滤、多选批量改分区/状态/必填与批量绑定区块） |
| `002c-project-dict-registry.md` | Done | 002c-project-dict-registry（PostgreSQL 项目级字典表 pde_project_dicts 与 CRUD REST 接口） |
| `002d-parent-sync-and-wide-table.md` | Done | 002d-parent-sync-and-wide-table（从父页同步迁入组件内 + 平铺表格宽屏展开弹窗） |
| `003a-version-semantic-summary.md` | Done | 003a-version-semantic-summary（版本快照自动递增版本号、快捷标签、语义摘要与清晰 Diff Tab） |
| `004a-sql-model-schema-and-api.md` | Done | 004a-sql-model-schema-and-api（PostgreSQL 项目多表结构与表关系持久化及 REST 接口） |
| `004b-studio-left-sql-models-panel.md` | Done | 004b-studio-left-sql-models-panel（左侧工作台「表与关系」面板：批量导入 DDL 与 1:N/N:1/1:1 维护） |
| `004c-generate-form-from-relations.md` | Done | 004c-generate-form-from-relations（根据主表及 1:N / N:1 关系一键生成表单页） |
| `fix-003-typecheck-and-docs-sync.md` | Done | fix-003-typecheck-and-docs-sync（全仓 vue-tsc 零报错核验与 API_SPEC/ARCHITECTURE/PRD 文档对齐） |
| `005a-project-dict-sidebar.md` | Done | 005a-project-dict-sidebar（左侧工作台「项目字典」Tab 面板与 CRUD 封装，对接 002c 接口） |
| `005b1-field-dict-binding-and-preview.md` | Done | 005b1-field-dict-binding-and-preview（EntityField.dictCode 绑定、演示态彩色 Tag 与 Mock 采样联动） |
| `005b2-dict-codegen-export.md` | Done | 005b2-dict-codegen-export（项目字典常量文件与 Element Plus 字典下拉/Tag 代码导出穿透） |
| `005c-sql-relations-backend-codegen.md` | Done | 005c-sql-relations-backend-codegen（004 多表 1:N 事务保存与 N:1 LEFT JOIN 向后端代码生成穿透） |
| `006a1-editable-subtable-schema-and-ui.md` | Done | 006a1-editable-subtable-schema-and-ui（主子表行内编辑区块 EditableSubTable 定义与画布/演示态编辑） |
| `006a2-subtable-aggregate-and-export.md` | Done | 006a2-subtable-aggregate-and-export（子表行内/主表聚合公式 SUM/COUNT 与 Element Plus 可编辑子表导出） |
| `006b-relation-picker-component.md` | Done | 006b-relation-picker-component（N:1 关联主数据弹窗选择器 relation_picker 全链路与 004c 默认映射） |
| `006c1-excel-dict-validation-backend.md` | Done | 006c1-excel-dict-validation-backend（Excel 后端导出/导入接入项目字典转译与合法性校验） |
| `006c2-excel-buttons-and-import-modal.md` | Done | 006c2-excel-buttons-and-import-modal（Excel 前端导出/导入按钮预设、上传错误回显弹窗代码生成与演示态模拟） |
| `007a-workflow-binding-and-status-dict.md` | Done | 007a-workflow-binding-and-status-dict（业务页面与 FlowCanvas 审批流绑定及状态枚举自动推导） |
| `007b-demo-workflow-runner.md` | Done | 007b-demo-workflow-runner（DemoPreviewModal 审批流真运行：提交/分支/驳回/按钮显隐） |
| `008a1-reverse-sync-scanner-api.md` | Done | 008a1-reverse-sync-scanner-api（Code-to-Schema 反向扫描接口） |
| `008a2-reverse-sync-ui-and-hooks.md` | Done | 008a2-reverse-sync-ui-and-hooks（反向同步前端面板与 Hook 绑定） |
| `008b1-rbac-permission-matrix-ui.md` | Done | 008b1-rbac-permission-matrix-ui（页面/字段/按钮级 RBAC 权限矩阵建模 UI） |
| `008b2-rbac-dual-codegen-export.md` | Done | 008b2-rbac-dual-codegen-export（RBAC 权限双端代码生成穿透） |
| `009a1-ai-module-planner-api.md` | Done | 009a1-ai-module-planner-api（项目级 AI 业务模块规划接口） |
| `009a2-ai-module-planner-modal.md` | Done | 009a2-ai-module-planner-modal（一句话生成完整业务模块弹窗与导入） |
| `009b1-backend-core-pytest-suite.md` | Done | 009b1-backend-core-pytest-suite（后端核心服务与边界单测补全） |
| `009b2-frontend-vitest-and-verify-gate.md` | Done | 009b2-frontend-vitest-and-verify-gate（前端 Vitest 单测与 verify.py 门禁接入） |
| `009c1-refactor-ai-service-split.md` | Done | 009c1-refactor-ai-service-split（拆分 pde_ai_service.py 超 200 行模块） |
| `009c2-refactor-demo-modal-split.md` | Done | 009c2-refactor-demo-modal-split（拆分 DemoPreviewModal.vue 超 200 行模块） |
| `010a-ui-collapsible-layout-and-header.md` | Approved | 010a-ui-collapsible-layout-and-header（外层导航/内层页面树可折叠 + 已登录 Header 精简 + 防横向溢出） |
| `010b-studio-topbar-grouping-and-error-boundary.md` | Approved | 010b-studio-topbar-grouping-and-error-boundary（顶栏工程工具下拉收口 + StudioErrorBoundary 局部异常隔离） |
| `010c-ui-guides-uuid-guard-and-ai-timer.md` | Approved | 010c-ui-guides-uuid-guard-and-ai-timer（审批流引导提示 + UUID 守卫防 422 + AI 规划计时与取消） |
