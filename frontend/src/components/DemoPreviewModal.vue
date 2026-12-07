<template>
  <div class="demo-overlay">
    <header class="demo-header">
      <div class="dh-left">
        <button v-if="pageHistory.length" type="button" class="back-nav-btn" @click="goBackPage">← 返回上一页 ({{ pageHistory[pageHistory.length - 1].page.meta.pageName }})</button>
        <span class="demo-badge">▶ 实时交互演示模式</span>
        <strong>{{ activePage.meta.pageName }}</strong>
        <div class="mode-pills" title="切换当前页面的运行模式（新增 / 编辑 / 查看只读）">
          <button v-for="m in (['create', 'edit', 'view'] as const)" :key="m" type="button" :class="{ active: activePageMode === m }" @click="switchMainPageMode(m)">{{ m === 'create' ? '新增态' : m === 'edit' ? '编辑态' : '只读态' }}</button>
        </div>
        <span v-if="modalStack.length" class="breadcrumb-tip">（当前已打开 {{ modalStack.length }} 层子页面弹窗）</span>
      </div>
      <div class="dh-right">
        <select v-model="previewRole" class="rbac-sel"><option v-for="r in RBAC_ROLES" :key="r" :value="r">👤 预览角色: {{ r }}</option></select>
        <select v-model="previewGroup" class="rbac-sel"><option v-for="g in RBAC_GROUPS" :key="g" :value="g">👥 预览分组: {{ g }}</option></select>
        <button class="tool-btn" :class="{ active: showMockDrawer }" @click="showMockDrawer = !showMockDrawer">🗄️ Mock 数据与接口模拟 ({{ apiLogs.length }})</button>
        <button class="tool-btn" @click="regenerateMock(5)">🎲 重新生成 5 条 Mock</button>
        <button class="close-demo-btn" @click="$emit('close')">✕ 退出演示</button>
      </div>
    </header>
    <div v-if="toastMsg" class="demo-toast">{{ toastMsg }}</div>
    <div class="demo-body">
      <main class="demo-stage"><div class="stage-container">
        <DemoWorkflowBar v-if="boundFlowPage" :workflow="boundFlowPage.workflow" :current-status="workflowStatus" :role="previewRole" :row="workflowRow" @action="handleWorkflowAction" />
        <div v-if="pageHistory.length" class="stage-breadcrumb">
          <button type="button" class="inline-back-btn" @click="goBackPage">← 返回「{{ pageHistory[pageHistory.length - 1].page.meta.pageName }}」</button>
          <span class="bc-sep">/</span><span class="bc-cur">{{ activePage.meta.pageName }}</span>
        </div>
        <DemoBlockStage
          v-for="blk in activePage.blocks" :key="blk.id" :blk="blk" :page="activePage" :page-mode="activePageMode"
          :form-state="formState" :field-states="fieldStates" :filter-state="filterState" :displayed-rows="displayedRows"
          :selected-row-ids="selectedRowIds" :is-all-selected="isAllSelected" :project-dicts="projectDicts"
          :preview-role="previewRole" :preview-group="previewGroup" :workflow-status="workflowStatus"
          @trigger-button="(b, r) => triggerDemoButton(b, actionDeps, r)" @filter-search="handleFilterSearch" @filter-reset="handleFilterReset"
          @toggle-all="toggleSelectAll" @toggle-row="toggleSelectRow" @field-trigger="(fk, v, t) => onFieldTrigger(activePage, fk, v, t)"
          @open-picker="openRelationPicker('main', $event)" @submit-form="onSubmitMain"
          @sub-update="refreshSubtableComputed(activePage, formState, fieldStates, $event)"
          @sub-cell="onSubCell($event, activePage, formState, fieldStates)" @tab-changed="loadPageRuntimeState(activePage)"
        />
      </div></main>
      <DemoMockDrawer v-if="showMockDrawer" :page-endpoints="pageEndpoints" :mock-count="mockRows.length" :mock-json-text="mockJsonText" :api-logs="apiLogs" @test-endpoint="testEndpointMock" @regenerate-mock="regenerateMock" @apply-mock-json="applyMockJson" @clear-logs="apiLogs.splice(0)" />
    </div>
    <DemoSubpageModal
      v-if="topModal" :modal="topModal" :project-dicts="projectDicts" :preview-role="previewRole" :preview-group="previewGroup"
      @close="modalStack.pop()" @switch-mode="switchModalMode" @field-trigger="onModalFieldTrigger"
      @open-picker="openRelationPicker('modal', $event)" @submit-form="onSubmitModal"
      @sub-update="refreshSubtableComputed(topModal.page, topModal.formState, topModal.fieldStates, $event)"
      @sub-cell="onSubCell($event, topModal.page, topModal.formState, topModal.fieldStates)"
      @tab-changed="runComputedFields(topModal.page.domainModel.entities[0]?.fields, { formState: topModal.formState, fieldStates: topModal.fieldStates })"
    />
    <RelationPickerModal :visible="!!pickerState" :title="pickerFieldObj ? `选择${pickerFieldObj.label || pickerState?.fk}` : '选择主数据'" :target-table="pickerFieldObj?.uiProps?.relationTargetTable || 'master_data'" :value-field="pickerFieldObj?.uiProps?.relationValueField" :display-field="pickerFieldObj?.uiProps?.relationDisplayField" @close="pickerState = null" @select="onRelationPicked" />
  </div>
</template>
<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue';
import type { ProjectDictItem } from '../api/pdeDictClient';
import type { PageOpenMode, PdeBlock, PdeSchema } from '../types/pde';
import { runComputedFields, runFieldEvents, runOnLoadApiFields, type PageRuntimeContext } from '../utils/actionRunner';
import { submitDemoForm, triggerDemoButton, type DemoActionDeps } from '../utils/demoPreviewActions';
import { getFieldObj, initScopedFormState, RBAC_GROUPS, RBAC_ROLES, refreshSubtableComputed } from '../utils/demoPreviewRuntime';
import { extractPageEndpoints, generateMockDataset, simulateFieldInitApi, simulateMockApiCall, type MockApiLog } from '../utils/mockApiEngine';
import { runWorkflowAction } from '../utils/workflowRunner';
import DemoWorkflowBar from './DemoWorkflowBar.vue';
import RelationPickerModal from './RelationPickerModal.vue';
import DemoBlockStage from './demo/DemoBlockStage.vue';
import DemoMockDrawer from './demo/DemoMockDrawer.vue';
import DemoSubpageModal, { type ModalStackItem } from './demo/DemoSubpageModal.vue';

const props = withDefaults(defineProps<{ currentPage: PdeSchema; allPages: PdeSchema[]; projectDicts?: ProjectDictItem[]; role?: string }>(), { role: 'admin' });
const emit = defineEmits<{ (e: 'close'): void; (e: 'sync-mock-data', rows: Record<string, any>[]): void }>();

const activePage = ref<PdeSchema>(JSON.parse(JSON.stringify(props.currentPage)));
const activePageMode = ref<PageOpenMode>(props.currentPage.meta.pageKind === 'form' ? 'create' : 'edit');
const pageHistory = reactive<Array<{ page: PdeSchema; mode: PageOpenMode }>>([]);
const showMockDrawer = ref(true);
const toastMsg = ref('');
const entId = computed(() => activePage.value.domainModel.entities[0]?.entityId || 'ent_default');
const mockRows = ref<Record<string, any>[]>(JSON.parse(JSON.stringify(activePage.value.mockData?.[entId.value] || [])));
if (!mockRows.value.length) mockRows.value = generateMockDataset(activePage.value, 5, props.projectDicts);
const mockJsonText = ref(JSON.stringify(mockRows.value, null, 2));
watch(mockRows, (val) => { mockJsonText.value = JSON.stringify(val, null, 2); emit('sync-mock-data', JSON.parse(JSON.stringify(val))); }, { deep: true });

const filterState = reactive<Record<string, any>>({});
const appliedFilters = reactive<Record<string, any>>({});
const formState = reactive<Record<string, any>>(initScopedFormState(activePage.value, mockRows.value[0] || {}));
const fieldStates = reactive<Record<string, { visible: boolean; disabled: boolean; required: boolean }>>({});
const selectedRowIds = ref<any[]>([]);
const apiLogs = reactive<MockApiLog[]>([]);
const modalStack = reactive<ModalStackItem[]>([]);
const topModal = computed(() => modalStack[modalStack.length - 1]);
const previewRole = ref(props.role || 'admin');
const previewGroup = ref(RBAC_GROUPS[0]);
const pickerState = ref<{ scope: 'main' | 'modal'; fk: string } | null>(null);
const openRelationPicker = (scope: 'main' | 'modal', fk: string) => { pickerState.value = { scope, fk }; };
const flashToast = (msg: string) => { toastMsg.value = msg; setTimeout(() => { if (toastMsg.value === msg) toastMsg.value = ''; }, 3200); };

const initExt = (pg: PdeSchema, tf: Record<string, any>, tfs: any, mode: PageOpenMode) =>
  void runOnLoadApiFields(pg.domainModel.entities[0]?.fields, { formState: tf, fieldStates: tfs }, mode, async (f) => { const r = await simulateFieldInitApi(f); apiLogs.unshift(r.log); return r.value; });

const loadPageRuntimeState = (pg: PdeSchema, params?: Record<string, any>, rowData?: Record<string, any>, modeOverride?: PageOpenMode) => {
  const mode: PageOpenMode = modeOverride || (params?.mode as PageOpenMode) || (pg.meta.pageKind === 'form' ? 'create' : 'edit');
  activePageMode.value = mode;
  const existing = JSON.parse(JSON.stringify(pg.mockData?.[pg.domainModel.entities[0]?.entityId || 'ent_default'] || []));
  mockRows.value = existing.length ? existing : generateMockDataset(pg, 5, props.projectDicts);
  Object.keys(fieldStates).forEach((k) => delete fieldStates[k]); Object.keys(formState).forEach((k) => delete formState[k]);
  Object.assign(formState, initScopedFormState(pg, mode === 'create' ? {} : (rowData || mockRows.value[0] || {}), params));
  runComputedFields(pg.domainModel.entities[0]?.fields, { formState, fieldStates });
  initExt(pg, formState, fieldStates, mode);
  Object.keys(filterState).forEach((k) => delete filterState[k]); Object.keys(appliedFilters).forEach((k) => delete appliedFilters[k]);
  selectedRowIds.value = [];
};
const switchMainPageMode = (mode: PageOpenMode) => { loadPageRuntimeState(activePage.value, { mode }, mockRows.value[0] || {}, mode); flashToast(`已切换为「${mode === 'create' ? '新增态' : mode === 'edit' ? '编辑态' : '只读态'}」`); };
const switchModalMode = (mode: PageOpenMode) => {
  if (!topModal.value) return;
  topModal.value.mode = mode;
  Object.keys(topModal.value.formState).forEach((k) => delete topModal.value!.formState[k]);
  Object.assign(topModal.value.formState, initScopedFormState(topModal.value.page, mode === 'create' ? {} : topModal.value.sourceRow, { ...topModal.value.params, mode }));
  runComputedFields(topModal.value.page.domainModel.entities[0]?.fields, { formState: topModal.value.formState, fieldStates: topModal.value.fieldStates });
  initExt(topModal.value.page, topModal.value.formState, topModal.value.fieldStates, mode);
};
const goBackPage = () => { if (!pageHistory.length) return; const p = pageHistory.pop()!; activePage.value = p.page; loadPageRuntimeState(p.page, undefined, undefined, p.mode); flashToast(`已返回「${p.page.meta.pageName}」`); };
const pageEndpoints = computed(() => extractPageEndpoints(activePage.value));
const displayedRows = computed(() => {
  const entries = Object.entries(appliedFilters).filter(([, v]) => v !== undefined && v !== null && String(v).trim() !== '');
  return !entries.length ? mockRows.value : mockRows.value.filter((r) => entries.every(([k, v]) => String(r[k] ?? '').toLowerCase().includes(String(v).toLowerCase())));
});
const isAllSelected = computed(() => displayedRows.value.length > 0 && displayedRows.value.every((r, i) => selectedRowIds.value.includes(r.id ?? i)));
const toggleSelectAll = () => { selectedRowIds.value = isAllSelected.value ? [] : displayedRows.value.map((r, i) => r.id ?? i); };
const toggleSelectRow = (id: any) => { const i = selectedRowIds.value.indexOf(id); if (i >= 0) selectedRowIds.value.splice(i, 1); else selectedRowIds.value.push(id); };
const boundFlowPage = computed(() => props.allPages.find((p) => p.meta.pageId === activePage.value.meta.boundWorkflowPageId && p.meta.pageKind === 'flow'));
const workflowStatus = computed(() => String(formState.status || ''));
const workflowRow = computed(() => ({ ...(displayedRows.value[0] || mockRows.value[0] || {}), status: workflowStatus.value }));
const handleWorkflowAction = (p: { action: 'submit' | 'approve' | 'reject'; comment: string }) => {
  if (!boundFlowPage.value) return;
  const res = runWorkflowAction(boundFlowPage.value.workflow, p.action, workflowRow.value, p.comment);
  formState.status = res.nextStatus;
  const targets = mockRows.value.filter((r, i) => selectedRowIds.value.includes(r.id ?? i));
  if (!targets.length && (displayedRows.value[0] || mockRows.value[0])) targets.push(displayedRows.value[0] || mockRows.value[0]);
  targets.forEach((r) => { r.status = res.nextStatus; });
  apiLogs.unshift({ id: `log_wf_${Date.now()}`, time: new Date().toLocaleTimeString(), method: 'POST', url: `/api/workflow/${p.action}`, status: 200, durationMs: 9, requestPayload: p, responseBody: res, summary: res.trace });
  flashToast(`🔀 ${res.trace}`);
};
const buildCtx = (row?: Record<string, any>): PageRuntimeContext => ({
  formState, fieldStates, currentRow: row || displayedRows.value[0] || {},
  selectedRows: mockRows.value.filter((r, i) => selectedRowIds.value.includes(r.id ?? i)),
  onReloadTable: () => { Object.assign(appliedFilters, JSON.parse(JSON.stringify(filterState))); flashToast('已按当前条件刷新列表数据'); },
  onReloadOptions: (t, v) => flashToast(`[联动] 已根据 ${v} 刷新 ${t} 下拉数据源`),
  onOpenModal: (pk, params, pr) => {
    const t = props.allPages.find((p) => p.meta.pageId === pk) || props.allPages.find((p) => p.meta.parentPageId === activePage.value.meta.pageId);
    if (!t) return flashToast(`未找到目标子页面 (${pk})`);
    const cp: PdeSchema = JSON.parse(JSON.stringify(t)); const er = pr || row || {};
    const m: PageOpenMode = (params?.mode as PageOpenMode) || (pr || row ? 'edit' : 'create');
    const fd = initScopedFormState(cp, m === 'create' ? {} : er, params); const mfs: any = {};
    runComputedFields(cp.domainModel.entities[0]?.fields, { formState: fd, fieldStates: mfs }); initExt(cp, fd, mfs, m);
    modalStack.push({ page: cp, mode: m, rowId: er?.id, sourceRow: JSON.parse(JSON.stringify(er)), params: { mode: m, ...params }, formState: fd, fieldStates: mfs });
  },
  onNavigate: (pk, params, pr) => {
    const t = props.allPages.find((p) => p.meta.pageId === pk);
    if (!t) return flashToast(`未找到目标页面 (${pk})`);
    pageHistory.push({ page: JSON.parse(JSON.stringify(activePage.value)), mode: activePageMode.value });
    const np: PdeSchema = JSON.parse(JSON.stringify(t)); const er = pr || row;
    const m: PageOpenMode = (params?.mode as PageOpenMode) || (er ? 'edit' : 'create');
    activePage.value = np; loadPageRuntimeState(np, { mode: m, ...params }, er, m); flashToast(`已进入「${t.meta.pageName}」`);
  },
  onCloseModal: () => { if (modalStack.length) modalStack.pop(); },
  onApiRequest: async (cfg, pl) => { const r = await simulateMockApiCall({ method: cfg.apiMethod || 'POST', url: cfg.apiUrl || '/api/mock/action', payload: pl, rowsStore: mockRows.value, fields: activePage.value.domainModel.entities[0]?.fields || [] }); apiLogs.unshift(r.log); if (r.updatedRows) mockRows.value = r.updatedRows; flashToast(`✅ ${r.message}`); },
  onInvokeHook: (h) => flashToast(`⚡ [Hook 钩子] 已触发 ${h}(ctx)`),
  onNotify: (_t, m) => flashToast(m), onConfirm: async (m) => window.confirm(m),
});
const actionDeps: DemoActionDeps = { activePage, activePageMode, allPages: props.allPages, projectDicts: props.projectDicts, mockRows, displayedRows, selectedRowIds, filterState, formState, apiLogs, flashToast, buildCtx };
const onFieldTrigger = (pg: PdeSchema, fk: string, val: any, tr: 'onChange' | 'onBlur' | 'onEnter') => { const ctx = buildCtx(); runFieldEvents(getFieldObj(pg, fk)?.events, tr, val, ctx); runComputedFields(pg.domainModel.entities[0]?.fields, ctx, fk); };
const onModalFieldTrigger = (fk: string, val: any, tr: 'onChange' | 'onBlur' | 'onEnter') => { if (!topModal.value) return; const ctx = { ...buildCtx(), formState: topModal.value.formState, fieldStates: topModal.value.fieldStates }; runFieldEvents(getFieldObj(topModal.value.page, fk)?.events, tr, val, ctx); runComputedFields(topModal.value.page.domainModel.entities[0]?.fields, ctx, fk); };
const handleFilterSearch = async () => { Object.assign(appliedFilters, JSON.parse(JSON.stringify(filterState))); const r = await simulateMockApiCall({ method: 'GET', url: pageEndpoints.value.find((e) => e.method === 'GET')?.url || `/api${activePage.value.meta.routePath}`, payload: { ...filterState }, rowsStore: mockRows.value, fields: activePage.value.domainModel.entities[0]?.fields || [] }); apiLogs.unshift(r.log); flashToast(`🔍 ${r.message}`); };
const handleFilterReset = () => { Object.keys(filterState).forEach((k) => delete filterState[k]); Object.keys(appliedFilters).forEach((k) => delete appliedFilters[k]); flashToast('已重置搜索条件'); };
const onSubCell = (p: { rowIndex: number; fieldKey: string; value: any }, pg: PdeSchema, f: any, fs: any) => { flashToast(`[子表联动] 第 ${p.rowIndex + 1} 行 ${p.fieldKey} 已改为 ${String(p.value)}`); refreshSubtableComputed(pg, f, fs); };
const onSubmitMain = async (blk: PdeBlock) => { await submitDemoForm(blk, activePage.value, activePageMode.value, formState, mockRows.value[0]?.id, actionDeps); flashToast(`✅ [${blk.title}] 提交成功`); };
const onSubmitModal = async (blk: PdeBlock) => { if (!topModal.value) return; await submitDemoForm(blk, topModal.value.page, topModal.value.mode, topModal.value.formState, topModal.value.rowId, actionDeps); modalStack.pop(); flashToast(`✅ 子页面 [${blk.title}] 提交成功`); };
const pickerFieldObj = computed(() => pickerState.value ? getFieldObj((pickerState.value.scope === 'modal' ? topModal.value?.page : activePage.value)!, pickerState.value.fk) : undefined);
const onRelationPicked = (row: Record<string, any>) => {
  const cur = pickerState.value; if (!cur) return;
  const pg = cur.scope === 'modal' ? topModal.value?.page : activePage.value; const form = cur.scope === 'modal' ? topModal.value?.formState : formState; if (!pg || !form) return;
  const up = getFieldObj(pg, cur.fk)?.uiProps || {}; form[cur.fk] = row[up.relationValueField || up.relationDisplayField || 'id'];
  for (const [sk, tf] of Object.entries(up.backfillMap || {})) form[tf] = row[sk];
  pickerState.value = null; if (cur.scope === 'modal') onModalFieldTrigger(cur.fk, form[cur.fk], 'onChange'); else onFieldTrigger(pg, cur.fk, form[cur.fk], 'onChange');
};
if (activePageMode.value === 'create') { Object.keys(formState).forEach((k) => delete formState[k]); Object.assign(formState, initScopedFormState(activePage.value, {})); }
runComputedFields(activePage.value.domainModel.entities[0]?.fields, { formState, fieldStates }); initExt(activePage.value, formState, fieldStates, activePageMode.value);
const regenerateMock = (c: number) => { mockRows.value = generateMockDataset(activePage.value, c, props.projectDicts); Object.assign(formState, JSON.parse(JSON.stringify(mockRows.value[0] || {}))); flashToast(`🎲 已自动生成 ${c} 条仿真 Mock 数据`); };
const applyMockJson = (txt: string) => { try { const p = JSON.parse(txt); if (!Array.isArray(p)) throw new Error(); mockRows.value = p; flashToast('✅ 已应用自定义 Mock JSON'); } catch { alert('Mock JSON 格式有误，请确保是合法的 JSON 数组'); } };
const testEndpointMock = async (ep: { method: string; url: string }) => { const r = await simulateMockApiCall({ method: ep.method, url: ep.url, payload: ep.method === 'GET' ? { ...filterState } : { ...formState }, rowsStore: mockRows.value, fields: activePage.value.domainModel.entities[0]?.fields || [] }); apiLogs.unshift(r.log); if (r.updatedRows) mockRows.value = r.updatedRows; flashToast(`🔌 ${r.message}`); };
</script>
<style src="./demo/demoPreview.css" scoped></style>
