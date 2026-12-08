# CODE_INDEX.md — Auto-Generated Structural Map (Agent-Readable)

> Do NOT edit manually. Run `python3 scripts/gen_code_index.py` after file/symbol changes.

## Backend (`backend/src/`)

| File | Exports | Internal Deps | Summary |
| :--- | :--- | :--- | :--- |
| `backend/src/api/auth.py` | dev_login, register, login, get_me, passcode_login, get_auth_mode | src.api.deps, src.config, src.repositories.user_repo, src.schemas.auth | 鉴权接口：支持开发一键登录、个人密钥门禁、正式注册与密码登录。 |
| `backend/src/api/deps.py` | create_access_token, get_user_repo, get_pde_repo, get_pde_service, get_pde_ai_service, get_current_auth, require_writable | src.config, src.repositories.pde_repo, src.repositories.user_repo, src.schemas.auth, src.services.pde_ai_service, src.services.pde_service | FastAPI 依赖注入装配与 JWT 鉴权。 |
| `backend/src/api/pde.py` | list_projects, create_project, update_project, delete_project, list_pages, create_page, save_page, delete_page, list_page_versions, create_page_version, rollback_page_version, ai_modify_page, create_page_from_image, stream_page_from_image, export_frontend_zip, sync_to_local_workspace | src.api.deps, src.schemas.auth, src.schemas.pde, src.services.pde_ai_service, src.services.pde_service | PDE 项目、页面契约、历史版本快照与 AI Patch REST 接口。 |
| `backend/src/api/pde_dict.py` | get_pde_dict_repo, list_dicts, upsert_dict, delete_dict | src.api.deps, src.repositories.pde_dict_repo, src.schemas.auth, src.schemas.pde_dict | 项目级字典 REST 接口：GET 列表 / PUT 创建更新 / DELETE 删除（按项目隔离）。 |
| `backend/src/api/pde_model.py` | get_pde_model_repo, get_models, upsert_models | src.api.deps, src.repositories.pde_model_repo, src.schemas.auth, src.schemas.pde_model | PDE 项目 SQL 表结构与关系 REST 接口：GET 读回 / PUT 全量保存。 |
| `backend/src/api/pde_planner.py` | ai_plan_module | src.api.deps, src.schemas.auth, src.schemas.pde_planner, src.services.pde_planner_service | 项目级 Multi-Step AI 规划器 REST 接口（009a1）：SSE 流式推送规划步骤与草案。 |
| `backend/src/api/pde_reverse_sync.py` | reverse_sync_from_local | src.api.deps, src.schemas.auth, src.schemas.pde_reverse_sync, src.services.pde_reverse_sync_service | Code-to-Schema 反向同步 REST 接口（008a1）：只读扫描本地工程，绝不修改目标目录。 |
| `backend/src/config.py` | Settings | - | 全局配置：优先向上查找 .env；找不到时回落到 backend/.env，保证启动目录无关。 |
| `backend/src/infra/http_client.py` | create_http_client, close_http_client | - | 全局异步 HTTPX 客户端生命周期管理（供 LLM / 视觉模型长耗时调用复用连接池）。 |
| `backend/src/infra/migrate.py` | run_migrate | src.config | 跨平台数据库自动建库与建表脚本：初始化 PG_DSN 并执行 init_db.sql。 |
| `backend/src/infra/postgres.py` | create_pg_pool, close_pg_pool | - | PostgreSQL 异步连接池生命周期管理（psycopg3）。 |
| `backend/src/main.py` | lifespan, catch_exceptions_middleware, health | src.api, src.config, src.infra.http_client, src.infra.postgres, src.repositories.pde_repo | FastAPI 应用入口：通过 lifespan 托管单库 PostgreSQL / HTTPX 连接池与全局异常日志。 |
| `backend/src/repositories/pde_dict_repo.py` | PdeDictRepo | - | 项目级字典表数据仓库（显式异步 SQL，无 ORM）。 |
| `backend/src/repositories/pde_model_repo.py` | PdeModelRepo | - | PDE 项目 SQL 表结构仓库（显式异步 SQL，无 ORM）。 |
| `backend/src/repositories/pde_repo.py` | PdeRepo | - | PDE 项目、页面契约与历史版本快照数据仓库（显式异步 SQL，无 ORM）。 |
| `backend/src/repositories/user_repo.py` | UserRepo | - | 用户与权限数据仓库（支持角色、分组与 PBKDF2 密码校验）。 |
| `backend/src/schemas/auth.py` | AuthContext, DevLoginRequest, RegisterRequest, LoginRequest, PasscodeLoginRequest | - | 鉴权上下文与登录注册请求模型。 |
| `backend/src/schemas/pde.py` | PdeProjectCreate, PdeProjectUpdate, PdePageUpsert, PdeVersionCreate, PdeAiModifyRequest, PdeAiModifyResponse, PdeFromImageRequest, PdeFromImageResponse | - | PDE 项目、页面契约、历史版本快照与 AI Ops 请求模型。 |
| `backend/src/schemas/pde_dict.py` | DictOptionItem, ProjectDictUpsert | - | 项目级字典表请求模型（一处维护、全项目联动）。 |
| `backend/src/schemas/pde_model.py` | SqlColumnDef, SqlTableDef, SqlRelationDef, ProjectSqlModelsUpsert | - | PDE 项目 SQL 表结构与关系请求模型（多表建模 + 1:N / N:1 / 1:1 关联）。 |
| `backend/src/schemas/pde_planner.py` | AiModulePlanRequest, AiModulePlanBundle | - | 项目级 Multi-Step AI 规划器请求与草案模型（009a1）。 |
| `backend/src/schemas/pde_reverse_sync.py` | ReverseSyncRequest, HookItem, ScannedSchemaItem, ReverseSyncResponse | - | Code-to-Schema 反向同步请求模型（008a1）：只读扫描本地工程的 Schema 与手写 Hook 清单。 |
| `backend/src/services/pde_ai_fallback.py` | prune_schema_for_llm | src.schemas.pde | PDE AI 规则兜底与 JSON 修复/校验工具（009c1 自 pde_ai_service.py 拆出）：无 Key 时按规则确定性生成 ops[]。 |
| `backend/src/services/pde_ai_prompts.py` | - | - | PDE AI 提示词常量（009c1 自 pde_ai_service.py 拆出）：Ops 系统提示词与视觉识图扫描/结构化/系统提示词。 |
| `backend/src/services/pde_ai_service.py` | PdeAiService | src.config, src.schemas.pde, src.services.pde_ai_fallback, src.services.pde_ai_prompts, src.services.pde_vision_parser | PDE AI 修改服务（009c1 拆分后仅保留 HTTP 调用与流式编排）：调用 LLM 生成 ops[] 与识图建页，并 100% 兼容重导出拆分模块符号。 |
| `backend/src/services/pde_planner_service.py` | PdePlannerService | src.config, src.schemas.pde_planner | 项目级 Multi-Step AI 规划器服务（009a1）：SSE 分步推送 + 无 Key 离线确定性兜底。 |
| `backend/src/services/pde_reverse_sync_service.py` | scan_local_workspace | src.schemas.pde_reverse_sync | Code-to-Schema 反向同步扫描服务（008a1）：只读解析本地工程的 Schema 与手写 Hook。 |
| `backend/src/services/pde_seed.py` | build_default_pages | - | PDE 默认演示种子数据：与前端 PDE v1.5 四类画布模板保持一致。 |
| `backend/src/services/pde_service.py` | PdeService | src.repositories.pde_repo, src.schemas.pde, src.services.pde_seed | PDE 业务编排服务：默认演示项目自动初始化、页面持久化与版本快照回滚。 |
| `backend/src/services/pde_vision_parser.py` | - | - | PDE 视觉识图解析器（009c1 自 pde_ai_service.py 拆出）：视觉 JSON / 流式行清单 → 完整 PdeSchema。 |

## Frontend (`frontend/src/`)

| File | Exports / Component |
| :--- | :--- |
| `frontend/src/api/client.ts` | UserInfo, AuthResponse, apiUrl, apiRequest, fetchAuthMode, devLogin, passcodeLogin, loginUser, registerUser, fetchMe |
| `frontend/src/api/pdeClient.ts` | AiModifyResult, listPdeProjects, createPdeProject, updatePdeProject, deletePdeProject, listPdePages, savePdePage, deletePdePage, listPageVersions, createPageVersion, rollbackPageVersion, aiModifyPdePage, createPageFromImage |
| `frontend/src/api/pdeDictClient.ts` | ProjectDictOption, ProjectDictItem, listProjectDicts, upsertProjectDict, deleteProjectDict |
| `frontend/src/App.vue` | App |
| `frontend/src/components/AdminCanvas.vue` | AdminCanvas |
| `frontend/src/components/AiChatDrawer.vue` | AiChatDrawer |
| `frontend/src/components/AiModulePlannerModal.vue` | AiModulePlannerModal |
| `frontend/src/components/ApiTester.vue` | ApiTester |
| `frontend/src/components/BlockRenderer.vue` | BlockRenderer |
| `frontend/src/components/CodegenPreviewModal.vue` | CodegenPreviewModal |
| `frontend/src/components/demo/DemoBlockStage.vue` | DemoBlockStage |
| `frontend/src/components/demo/DemoMockDrawer.vue` | DemoMockDrawer |
| `frontend/src/components/demo/DemoSubpageModal.vue` | DemoSubpageModal |
| `frontend/src/components/DemoPreviewModal.vue` | DemoPreviewModal |
| `frontend/src/components/DemoWorkflowBar.vue` | DemoWorkflowBar |
| `frontend/src/components/EditableSubTable.vue` | EditableSubTable |
| `frontend/src/components/FlowCanvas.vue` | FlowCanvas |
| `frontend/src/components/PageMenuSidebar.vue` | PageMenuSidebar |
| `frontend/src/components/panels/BlockConfigPanel.vue` | BlockConfigPanel |
| `frontend/src/components/panels/DomainModelPanel.vue` | DomainModelPanel |
| `frontend/src/components/panels/FieldBatchToolbar.vue` | FieldBatchToolbar |
| `frontend/src/components/panels/FieldUiPropsEditor.vue` | FieldUiPropsEditor |
| `frontend/src/components/panels/FieldWideTableModal.vue` | FieldWideTableModal |
| `frontend/src/components/panels/PageMetaPanel.vue` | PageMetaPanel |
| `frontend/src/components/panels/WorkflowConfigPanel.vue` | WorkflowConfigPanel |
| `frontend/src/components/PasscodeGate.vue` | PasscodeGate |
| `frontend/src/components/PdeProjectManager.vue` | PdeProjectManager |
| `frontend/src/components/PermissionMatrixModal.vue` | PermissionMatrixModal |
| `frontend/src/components/ProjectDictsSidebar.vue` | ProjectDictsSidebar |
| `frontend/src/components/RelationPickerModal.vue` | RelationPickerModal |
| `frontend/src/components/ReverseSyncModal.vue` | ReverseSyncModal |
| `frontend/src/components/ScreenCanvas.vue` | ScreenCanvas |
| `frontend/src/components/SqlModelsSidebar.vue` | SqlModelsSidebar |
| `frontend/src/components/StudioErrorBoundary.vue` | StudioErrorBoundary |
| `frontend/src/components/VersionDiffBody.vue` | VersionDiffBody |
| `frontend/src/components/VersionDiffModal.vue` | VersionDiffModal |
| `frontend/src/composables/useAiPlanStream.ts` | PlanTable, PlanRelation, PlanDict, PlanPage, PlanBundle, useAiPlanStream |
| `frontend/src/data/blockTemplates.ts` | BlockTemplateItem, BLOCK_TEMPLATES, createBlockFromTemplate |
| `frontend/src/data/buttonPresets.ts` | ButtonPresetTpl, BUTTON_PRESETS |
| `frontend/src/data/defaultPages.ts` | defaultPages |
| `frontend/src/data/elementComponentCatalog.ts` | ElementComponentMeta, ELEMENT_COMPONENT_CATALOG, getComponentMeta |
| `frontend/src/main.ts` | - |
| `frontend/src/types/pde.ts` | EditableSubTableProps, FieldOptionItem, UiComponentProps, GridRect, FieldEventRule, ButtonActionConfig, FieldPermissionSpec, ButtonPermissionSpec, ActionButtonItem, ApiSourceSpec, ComputeSpec, EntityField, PdeBlock, WorkflowNode, WorkflowEdge, PdeSchema, PdeProjectItem, PdePageRecord, PdeVersionItem |
| `frontend/src/utils/actionRunner.ts` | PageRuntimeContext, runFieldEvents, runButtonAction, runComputedFields, isFieldReadonly, runOnLoadApiFields |
| `frontend/src/utils/aiMockModifier.ts` | applySimulatedAiInstruction |
| `frontend/src/utils/backendExporter.ts` | toEntitySlug, toTableName, toClassName, generateBackendPageFiles, generateBackendProjectBundle, generateBackendProjectBundle, generateBackendProjectBundle |
| `frontend/src/utils/backendRelationExporter.ts` | ProjectSqlModels, collectTableRelations, buildRelationDdlSql, buildRelationSchemaFields, buildRelationRepoMethods |
| `frontend/src/utils/demoPreviewActions.ts` | DemoActionDeps, triggerDemoButton, submitDemoForm |
| `frontend/src/utils/demoPreviewRuntime.ts` | RBAC_ROLES, RBAC_GROUPS, collectFormKeys, collectSubTableKeys, initScopedFormState, getFieldObj, getFieldLabel, getActiveTabId, getActiveTabBlocks, resolveFieldDictOptions, resolveDictTag, canReadField, canWriteField, canSeeButton, pickBlockPayload, buildSubTablePayload, refreshSubtableComputed |
| `frontend/src/utils/dictExporter.ts` | generateFrontendDictFile, PROJECT_DICTS, getDictOptions, getDictLabel, getDictTagType, renderDictSelectHtml, renderDictTableColHtml |
| `frontend/src/utils/excelDictHelper.ts` | buildExcelDictMapsPython, buildExcelDictCoerceSnippet |
| `frontend/src/utils/excelFrontendSnippet.ts` | hasExcelButtons, renderExcelImportModalVue, renderExcelScriptSnippet, exportRowsAsCsvDownload |
| `frontend/src/utils/frontendExporter.ts` | GeneratedFileMap, generateCoreRuntimeFiles, HttpRequestOptions, pdeHttpRequest, PdePageProps, PdePageContext, usePdePage, installPdeErrorLocator, PageNodeBundle, generatePageTriplet, buildPageNodeBundle, use, generateModuleFolderBundles, generatedRoutes, generateStarterShellFiles, generateProjectScaffoldBundle, generateProjectScaffoldBundle, generateProjectScaffoldBundle, generateSafeIncrementalBundle, generateSafeIncrementalBundle, generateSafeIncrementalBundle |
| `frontend/src/utils/htmlExporter.ts` | exportStandaloneHtml |
| `frontend/src/utils/mockApiEngine.ts` | MockApiLog, generateSingleMockRow, generateMockDataset, extractPageEndpoints, simulateMockApiCall, simulateFieldInitApi |
| `frontend/src/utils/pdeOpsApplier.ts` | PdeOp, PdeHighlights, validatePdeSchema, computeHighlights, diffPdeSchema, syncChildFieldsFromParent, applyPdeOps |
| `frontend/src/utils/permissionExporter.ts` | generateFrontendPermissionRuntime, PdeFieldPermission, PdeButtonPermission, PdeCurrentUser, getCurrentUser, canReadField, canWriteField, canUseButton, buildButtonPermissionAttr, buildBackendPermissionHelperPy |
| `frontend/src/utils/previewRuntime.ts` | evaluateComputeExpression, validateFieldValue, filterMockRows |
| `frontend/src/utils/relationFormGenerator.ts` | buildSchemaFromTableRelations |
| `frontend/src/utils/reusableFields.ts` | ReusableFieldPreset, listReusablePresets, saveReusablePreset, deleteReusablePreset |
| `frontend/src/utils/schemaDiff.ts` | MetaDiffItem, FieldDiffItem, BlockDiffItem, WorkflowNodeDiffItem, SchemaDiffResult, computeSchemaDiff |
| `frontend/src/utils/schemaVersionDiff.ts` | DiffPatchItem, LineDiffRow, SchemaDiffReport, computeLineDiff, diffPageSchemas, applySelectedPatches |
| `frontend/src/utils/sqlDdlParser.ts` | SqlColumnDef, SqlTableDef, SqlRelationDef, parseMultiSqlDdl |
| `frontend/src/utils/subtableCompute.ts` | evaluateAggregateExpression, recomputeSubtableRows, renderEditableSubTableVue |
| `frontend/src/utils/workflowRunner.ts` | WorkflowStepResult, WorkflowActionResult, evaluateConditionExpr, resolveNextApproval, runWorkflowAction, isButtonVisibleByStatus |
| `frontend/src/utils/workflowStatusSync.ts` | deriveWorkflowStatusOptions, buildWorkflowDictCode |
| `frontend/src/views/PdeStudioView.vue` | PdeStudioView |
| `frontend/src/views/SqlFieldImportView.vue` | SqlFieldImportView |
| `frontend/src/views/VisionImportView.vue` | VisionImportView |
| `frontend/src/vite-env.d.ts` | - |
