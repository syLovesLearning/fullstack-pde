<template>
  <div v-if="block" class="panel-card">
    <div class="panel-title">区块属性 · {{ block.type }}</div>
    <datalist id="pdeHookOptions">
      <option v-for="h in availableHooks || []" :key="`${h.source_file}#${h.name}`" :value="h.name">
        {{ h.source_file }}{{ h.signature ? ` · (${h.signature})` : '' }}
      </option>
    </datalist>
    <div class="field-row"><label>显示标题</label><input v-model="block.title" /></div>
    <div class="grid-2">
      <div class="field-row"><label>X 起点</label><input v-model.number="block.grid.x" type="number" min="0" max="11" /></div>
      <div class="field-row"><label>Y 起点</label><input v-model.number="block.grid.y" type="number" min="0" /></div>
      <div class="field-row"><label>宽度 (1-12)</label><input v-model.number="block.grid.w" type="number" min="1" max="12" /></div>
      <div class="field-row"><label>高度</label><input v-model.number="block.grid.h" type="number" min="1" max="20" /></div>
    </div>

    <div v-if="block.type === 'ButtonBar'" class="btn-mgr">
      <div class="sub-head">
        <span>按钮模板快速添加</span>
        <select v-model="selectedPresetIdx" @change="addPresetBtn">
          <option v-for="(p, i) in BUTTON_PRESETS" :key="p.name" :value="i">+ {{ p.name }}</option>
        </select>
      </div>
      <div v-for="(btn, idx) in block.props.buttons || []" :key="btn.id" class="btn-card">
        <div class="row-2">
          <input v-model="btn.label" placeholder="按钮文案" />
          <select v-model="btn.variant"><option value="primary">主按钮</option><option value="default">默认</option><option value="danger">危险</option><option value="ghost">虚线</option></select>
        </div>
        <input v-model="btn.interaction" placeholder="交互说明" />
        <div class="row-2">
          <select :value="btn.actionConfig?.actionType || 'apiRequest'" @change="setBtnActionType(btn, ($event.target as HTMLSelectElement).value)">
            <option value="apiRequest">动作: 接口请求 (apiRequest)</option>
            <option value="openModal">动作: 打开弹窗 (openModal)</option>
            <option value="navigate">动作: 页面跳转 (navigate)</option>
            <option value="uiAction">动作: UI 指令 (uiAction)</option>
            <option value="hook">动作: 原生钩子 (*.logic.ts)</option>
          </select>
          <input v-if="(btn.actionConfig?.actionType || 'apiRequest') === 'hook'" v-model="ensureAction(btn).onClickHook" list="pdeHookOptions" placeholder="钩子名如 onBatchApprove" />
          <input v-else-if="['openModal', 'navigate'].includes(btn.actionConfig?.actionType || '')" v-model="ensureAction(btn).targetPageKey" placeholder="目标页面 pageId" />
          <select v-else-if="btn.actionConfig?.actionType === 'uiAction'" v-model="ensureAction(btn).uiCommand">
            <option value="resetForm">重置表单</option>
            <option value="toggleAdvancedSearch">展开/收起搜索</option>
            <option value="copyField">复制字段</option>
            <option value="exportStream">标准流导出</option>
          </select>
          <input v-else v-model="btn.targetApi" placeholder="绑定接口如 POST /api/..." />
        </div>
        <div v-if="['openModal', 'navigate'].includes(btn.actionConfig?.actionType || '')" class="row-2">
          <select :value="btn.actionConfig?.pageMode || 'create'" @change="setBtnPageMode(btn, ($event.target as HTMLSelectElement).value as any)">
            <option value="create">打开模式: 新增态 (create)</option>
            <option value="edit">打开模式: 编辑态 (edit·带行数据)</option>
            <option value="view">打开模式: 查看只读 (view·带行数据)</option>
          </select>
          <span class="mode-badge-hint">{{ (btn.actionConfig?.pageMode || 'create') === 'create' ? '初始化空表单+接口回填' : '自动带入当前行数据' }}</span>
        </div>
        <div v-if="btn.actionConfig?.actionType === 'hook'" class="hook-hint">
          绑定至永不覆盖的 <code>*.logic.ts</code> → <code>{{ btn.actionConfig?.onClickHook || 'onAction' }}(ctx)</code>
        </div>
        <input
          :value="(btn.visibleWhenStatus || []).join(',')"
          placeholder="可见状态 (visibleWhenStatus)：逗号分隔如 draft,rejected，留空所有状态可见"
          @change="setVisibleStatus(btn, ($event.target as HTMLInputElement).value)"
        />
        <div class="row-foot">
          <label class="chk"><input type="checkbox" v-model="btn.confirmRequired" />需二次确认</label>
          <button class="del-sm" @click="block.props.buttons.splice(idx, 1)">删除</button>
        </div>
      </div>
    </div>

    <div v-if="['FilterBar', 'DataTable', 'FormSection', 'DetailCard'].includes(block.type)" class="field-row">
      <div class="bind-head">
        <label>绑定字段 ({{ selectedCount }}/{{ availableFields.length }})</label>
        <div class="bind-ops">
          <button type="button" class="mini-op" title="按字段契约顺序重排已勾选字段" @click="alignFieldsOrder">按契约排序</button>
          <template v-if="syncSourceBlocks.length > 0">
            <select v-model="syncTargetId" class="sync-sel" title="选择同步源区块">
              <option v-for="b in syncSourceBlocks" :key="b.id" :value="b.id">{{ b.title || b.type }}</option>
            </select>
            <button type="button" class="mini-op" title="保留已勾选字段，按源区块顺序追加缺失字段" @click="syncFromBlock(syncTargetId, 'append')">增量同步</button>
            <button type="button" class="mini-op" title="以源区块字段列表完全覆盖当前勾选" @click="syncFromBlock(syncTargetId, 'replace')">覆盖同步</button>
          </template>
          <button type="button" class="mini-op" @click="selectAllFields">全选</button>
          <button type="button" class="mini-op" @click="clearAllFields">清空</button>
          <button type="button" class="mini-op save-reuse" title="将当前已勾选字段存为复用模板" @click="saveBlockFieldsAsPreset">☆ 存为复用</button>
        </div>
      </div>
      <input v-if="availableFields.length > 5" v-model="fieldQuery" class="bind-search" placeholder="搜索字段名或 key..." />
      <div class="check-list">
        <label v-for="f in filteredFields" :key="f.key" class="chk-item">
          <input type="checkbox" :checked="hasField(f.key)" @change="toggleField(f.key)" />
          <span>{{ f.label }} <small class="key-muted">({{ f.key }})</small></span>
        </label>
        <div v-if="!filteredFields.length" class="empty-bind">无匹配字段</div>
      </div>
    </div>

    <div v-if="block.type === 'DataTable'" class="btn-mgr">
      <div class="sub-head row-foot">
        <span>表格操作栏按钮 (rowActions)</span>
        <button class="mini-add" @click="addRowAction">+ 新增操作</button>
      </div>
      <div v-for="(act, idx) in block.props.rowActions || []" :key="act.id" class="btn-card">
        <div class="row-2">
          <input v-model="act.label" placeholder="按钮文案（如：编辑/详情/删除）" />
          <select v-model="act.variant"><option value="primary">主按钮</option><option value="default">默认</option><option value="danger">危险</option><option value="ghost">虚线</option></select>
        </div>
        <div class="row-2">
          <select :value="act.actionConfig?.actionType || (act.targetApi ? 'apiRequest' : 'openModal')" @change="setBtnActionType(act, ($event.target as HTMLSelectElement).value)">
            <option value="openModal">动作: 弹窗打开行 (openModal)</option>
            <option value="navigate">动作: 跳转页面 (navigate)</option>
            <option value="apiRequest">动作: 行接口请求 (apiRequest)</option>
            <option value="hook">动作: 原生钩子 (*.logic.ts)</option>
          </select>
          <input v-if="['openModal', 'navigate'].includes(act.actionConfig?.actionType || (act.targetApi ? '' : 'openModal'))" v-model="ensureAction(act).targetPageKey" placeholder="目标子页 pageId" />
          <input v-else-if="act.actionConfig?.actionType === 'hook'" v-model="ensureAction(act).onClickHook" list="pdeHookOptions" placeholder="钩子名如 onRowCustom" />
          <input v-else v-model="act.targetApi" placeholder="接口如 DELETE /api/orders/:id" />
        </div>
        <div v-if="['openModal', 'navigate'].includes(act.actionConfig?.actionType || (act.targetApi ? '' : 'openModal'))" class="row-2">
          <select :value="act.actionConfig?.pageMode || 'edit'" @change="setBtnPageMode(act, ($event.target as HTMLSelectElement).value as any)">
            <option value="edit">打开模式: 编辑态 (edit·可修改)</option>
            <option value="view">打开模式: 查看态 (view·全只读)</option>
            <option value="create">打开模式: 复制新增 (create)</option>
          </select>
          <span class="mode-badge-hint">自动传入整行与 id</span>
        </div>
        <input
          :value="(act.visibleWhenStatus || []).join(',')"
          placeholder="可见状态 (visibleWhenStatus)：逗号分隔，留空所有状态可见"
          @change="setVisibleStatus(act, ($event.target as HTMLInputElement).value)"
        />
        <div class="row-foot">
          <label class="chk"><input type="checkbox" v-model="act.confirmRequired" />需二次确认</label>
          <button class="del-sm" @click="block.props.rowActions.splice(idx, 1)">删除</button>
        </div>
      </div>
    </div>

    <div v-if="block.type === 'FormSection'" class="grid-2">
      <div class="field-row"><label>表单列数</label><select v-model.number="block.props.columns"><option :value="1">单列</option><option :value="2">双列</option><option :value="3">三列</option></select></div>
      <div class="field-row"><label>提交文案</label><input v-model="block.props.submitText" /></div>
    </div>
    <div v-if="block.type === 'DetailCard'" class="field-row"><label>红线预警表达式</label><input v-model="block.props.alertRule" /></div>
    <div v-if="block.type === 'StepFlow'" class="field-row"><label>步骤节点（逗号分隔）</label><input :value="(block.props.steps || []).join(',')" @input="updateSteps" /></div>
    <div v-if="block.type === 'ChartPanel'" class="grid-2">
      <div class="field-row"><label>图表类型</label><select v-model="block.props.chartType"><option value="line">折线图</option><option value="bar">柱状图</option><option value="pie">饼图</option></select></div>
      <div class="field-row"><label>X 轴维度</label><input v-model="block.props.xAxis" /></div>
    </div>
    <div v-if="block.type === 'StatCards'" class="field-row">
      <label>KPI 指标项</label>
      <div v-for="(item, idx) in block.props.items" :key="idx" class="kpi-edit"><input v-model="item.label" /><input v-model="item.value" /></div>
    </div>
    <div v-if="block.type === 'TabGroup'" class="btn-mgr">
      <div class="sub-head"><span>Tab 标签页管理（点击画布内子区块可单独编辑）</span></div>
      <div v-for="(tb, idx) in block.props.tabs || []" :key="tb.id" class="btn-card">
        <div class="row-foot">
          <input v-model="tb.label" placeholder="Tab 名称" />
          <button v-if="(block.props.tabs || []).length > 1" class="del-sm" @click="block.props.tabs.splice(idx, 1)">删除</button>
        </div>
      </div>
    </div>
  </div>
  <div v-else class="empty-tip">点击画布区块查看配置</div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { BUTTON_PRESETS } from '../../data/buttonPresets';
import { saveReusablePreset } from '../../utils/reusableFields';
import type { EntityField, PdeBlock } from '../../types/pde';

const props = defineProps<{
  block?: PdeBlock;
  availableFields: EntityField[];
  allBlocks?: PdeBlock[];
  availableHooks?: Array<{ name: string; source_file: string; signature?: string }>;
}>();
const selectedPresetIdx = ref(0);
const fieldQuery = ref('');

const ensureAction = (btn: any) => {
  if (!btn.actionConfig) btn.actionConfig = { actionType: 'apiRequest' };
  return btn.actionConfig;
};
const setBtnPageMode = (btn: any, mode: 'create' | 'edit' | 'view') => {
  const act = ensureAction(btn);
  act.pageMode = mode;
  act.paramMapping = mode === 'create' ? { mode: 'create' } : { mode, id: '{{row.id}}' };
};
const setBtnActionType = (btn: any, val: string) => {
  const act = ensureAction(btn);
  act.actionType = val;
  if (val === 'hook' && !act.onClickHook) {
    act.onClickHook = `on${(btn.id || 'Action').replace(/[^a-zA-Z0-9]/g, '')}`;
  } else if ((val === 'openModal' || val === 'navigate') && !act.pageMode) {
    setBtnPageMode(btn, 'create');
  }
};
const setVisibleStatus = (btn: any, text: string) => {
  const list = text.split(',').map((s) => s.trim()).filter(Boolean);
  if (list.length) btn.visibleWhenStatus = list;
  else delete btn.visibleWhenStatus;
};
const addRowAction = () => {
  if (!props.block) return;
  props.block.props.rowActions = props.block.props.rowActions || [];
  props.block.props.rowActions.push({
    id: `row_act_${Date.now().toString().slice(-4)}`,
    label: '编辑',
    variant: 'default',
    interaction: '编辑当前行',
    targetApi: '',
    actionConfig: { actionType: 'openModal', pageMode: 'edit', paramMapping: { mode: 'edit', id: '{{row.id}}' } },
  });
};
const addPresetBtn = () => {
  if (!props.block) return;
  const tpl = BUTTON_PRESETS[selectedPresetIdx.value];
  if (!tpl) return;
  props.block.props.buttons = props.block.props.buttons || [];
  props.block.props.buttons.push({ ...structuredClone(tpl.button), id: `btn_${Date.now().toString().slice(-4)}` });
};
const listKey = () => (props.block?.type === 'DataTable' ? 'columns' : props.block?.type === 'FormSection' ? 'formFields' : props.block?.type === 'DetailCard' ? 'displayFields' : 'fields');
const getBlockFieldKeys = (b: PdeBlock): string[] => {
  const key = b.type === 'DataTable' ? 'columns' : b.type === 'FormSection' ? 'formFields' : b.type === 'DetailCard' ? 'displayFields' : 'fields';
  const raw = b.props?.[key];
  return Array.isArray(raw) ? raw.filter((item): item is string => typeof item === 'string') : [];
};
const syncTargetId = ref('');
const syncSourceBlocks = computed(() =>
  (props.allBlocks || []).filter(
    (b) => b.id !== props.block?.id && ['FilterBar', 'DataTable', 'FormSection', 'DetailCard'].includes(b.type) && getBlockFieldKeys(b).length > 0,
  ),
);
watch(syncSourceBlocks, (list) => {
  if (!list.some((b) => b.id === syncTargetId.value)) syncTargetId.value = list[0]?.id || '';
}, { immediate: true });
const syncFromBlock = (sourceBlockId: string, mode: 'append' | 'replace') => {
  if (!props.block) return;
  const src = syncSourceBlocks.value.find((b) => b.id === sourceBlockId) || syncSourceBlocks.value[0];
  if (!src) return;
  const keys = getBlockFieldKeys(src);
  const k = listKey();
  if (mode === 'replace') {
    props.block.props[k] = [...keys];
    return;
  }
  const current: string[] = props.block.props[k] || [];
  const merged = [...current];
  for (const key of keys) {
    if (!merged.includes(key)) merged.push(key);
  }
  props.block.props[k] = merged;
};
const alignFieldsOrder = () => {
  if (!props.block) return;
  const k = listKey();
  const current: string[] = props.block.props[k] || [];
  const checked = new Set(current);
  const ordered = props.availableFields.map((f) => f.key).filter((key) => checked.has(key));
  const extra = current.filter((key) => !ordered.includes(key));
  props.block.props[k] = [...ordered, ...extra];
};
const filteredFields = computed(() => {
  const q = fieldQuery.value.trim().toLowerCase();
  if (!q) return props.availableFields;
  return props.availableFields.filter((f) => f.label.toLowerCase().includes(q) || f.key.toLowerCase().includes(q));
});
const selectedCount = computed(() => (props.block?.props[listKey()] || []).length);
const selectAllFields = () => {
  if (!props.block) return;
  props.block.props[listKey()] = props.availableFields.map((f) => f.key);
};
const saveBlockFieldsAsPreset = () => {
  if (!props.block) return;
  const boundKeys: string[] = props.block.props[listKey()] || [];
  const chosen = props.availableFields.filter((f) => boundKeys.includes(f.key));
  if (!chosen.length) return alert('请先勾选至少一个字段');
  const name = prompt('请输入复用字段集名称：', `${props.block.title}字段集`);
  if (name === null) return;
  saveReusablePreset(name, chosen);
};
const clearAllFields = () => {
  if (!props.block) return;
  props.block.props[listKey()] = [];
};
const hasField = (key: string) => Boolean(props.block?.props[listKey()]?.includes(key));
const toggleField = (key: string) => {
  if (!props.block) return;
  const k = listKey(), list: string[] = props.block.props[k] || [];
  props.block.props[k] = list.includes(key) ? list.filter((i) => i !== key) : [...list, key];
};
const updateSteps = (e: Event) => {
  if (!props.block) return;
  props.block.props.steps = (e.target as HTMLInputElement).value.split(',').map((s) => s.trim()).filter(Boolean);
};
</script>

<style scoped>
.panel-card { display: flex; flex-direction: column; gap: 8px; font-size: 12px; }
.panel-title { font-weight: 700; color: #1e293b; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; }
.field-row { display: flex; flex-direction: column; gap: 4px; }
.grid-2, .row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
input, select { width: 100%; padding: 5px 8px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 12px; }
.btn-mgr { display: flex; flex-direction: column; gap: 8px; margin-top: 4px; }
.sub-head { display: flex; flex-direction: column; gap: 4px; font-weight: 600; }
.btn-card { background: #fff; border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px; display: flex; flex-direction: column; gap: 6px; }
.row-foot { display: flex; justify-content: space-between; align-items: center; }
.chk { display: flex; align-items: center; gap: 4px; font-size: 11px; }
.chk input { width: auto; }
.mini-add { border: 1px solid #cbd5e1; background: #fff; color: #2563eb; padding: 2px 8px; border-radius: 4px; cursor: pointer; font-size: 11px; }
.del-sm { border: none; background: #fee2e2; color: #dc2626; padding: 2px 6px; border-radius: 4px; cursor: pointer; font-size: 11px; }
.bind-head { display: flex; justify-content: space-between; align-items: center; }
.bind-ops { display: flex; gap: 4px; flex-wrap: wrap; align-items: center; }
.bind-ops .sync-sel { width: auto; max-width: 130px; min-width: 84px; flex: 0 1 auto; }
.mini-op { border: 1px solid #cbd5e1; background: #fff; color: #334155; border-radius: 4px; padding: 1px 6px; font-size: 11px; cursor: pointer; }
.mini-op:hover { background: #eff6ff; color: #2563eb; }
.save-reuse { border-color: #f59e0b; color: #b45309; background: #fffbeb; }
.bind-search { padding: 4px 8px; font-size: 11px; }
.check-list { display: flex; flex-direction: column; gap: 5px; max-height: 240px; overflow-y: auto; padding: 6px; background: #fff; border: 1px solid #e2e8f0; border-radius: 4px; }
.key-muted { color: #64748b; }
.empty-bind { font-size: 11px; color: #94a3b8; text-align: center; padding: 6px; }
.chk-item { display: flex; align-items: center; gap: 6px; cursor: pointer; flex-shrink: 0; }
.chk-item input { width: auto; }
.kpi-edit { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-bottom: 4px; }
.mode-badge-hint { font-size: 10px; color: #475569; background: #f1f5f9; padding: 4px 6px; border-radius: 4px; display: flex; align-items: center; }
.hook-hint { font-size: 11px; color: #0369a1; background: #f0f9ff; border: 1px dashed #7dd3fc; padding: 4px 6px; border-radius: 4px; }
.empty-tip { padding: 20px; text-align: center; color: #94a3b8; font-size: 12px; }
</style>
