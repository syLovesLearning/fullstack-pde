<template>
  <div v-if="entity" class="panel-card">
    <div class="panel-header">
      <span>字段契约</span>
      <div class="hdr-ops">
        <div class="mode-switch">
          <button :class="{ active: viewMode === 'card' }" @click="viewMode = 'card'">卡片详情</button>
          <button :class="{ active: viewMode === 'table' }" @click="viewMode = 'table'">平铺表格</button>
        </div>
        <button v-if="canSyncParent" class="sync-parent-btn" title="从父页面表格增量同步字段（已有不变、不同新增、额外保留）" @click.stop="$emit('syncFromParent')">⇅ 从父页同步</button>
        <button v-if="viewMode === 'table'" class="wide-btn" title="宽屏批量编辑字段" @click="showWideModal = true">⤢ 展开</button>
        <button class="reuse-btn" title="把当前页全部字段存为复用模板" @click="saveAllAsPreset">☆</button>
        <button class="add-btn" @click="addField">+ 新增</button>
      </div>
    </div>

    <div v-if="reusableList.length" class="reuse-box">
      <div class="reuse-head" @click="showReuseBox = !showReuseBox">
        <strong>♻️ 可复用字段库 ({{ reusableList.length }})</strong>
        <span>{{ showReuseBox ? '▾' : '▸' }}</span>
      </div>
      <div v-if="showReuseBox" class="reuse-items">
        <div v-for="rp in reusableList" :key="rp.id" class="reuse-row">
          <div class="reuse-info">
            <strong>{{ rp.name }}</strong>
            <small>{{ rp.fields.map(x => x.label).join('、') }}</small>
          </div>
          <div class="reuse-actions">
            <button class="copy-field-btn" @click="applyReusablePreset(rp)">+ 引入</button>
            <button class="del-btn" @click="removePreset(rp.id)">✕</button>
          </div>
        </div>
      </div>
    </div>

    <div v-if="copyToast" class="dm-copy-toast">{{ copyToast }}</div>
    <template v-if="viewMode === 'table'">
      <div class="grp-filter-bar">
        <span class="gf-label">分区：</span>
        <button class="fpill" :class="{ active: !activeGroupFilter }" @click="activeGroupFilter = ''">全部</button>
        <button
          v-for="g in allGroupNames"
          :key="g"
          class="fpill"
          :class="{ active: activeGroupFilter === g }"
          @click="activeGroupFilter = activeGroupFilter === g ? '' : g"
        >{{ g }}</button>
      </div>
      <FieldBatchToolbar
        :selected-count="selectedKeys.length"
        :blocks="blocks || []"
        :group-suggestions="allGroupNames"
        @set-group="batchSetGroup"
        @set-status="batchSetStatus"
        @set-required="batchSetRequired"
        @bind-to-block="batchBindToBlock"
        @clear-selection="clearSelection"
      />
    </template>
    <div ref="groupListRef" class="group-list">
      <div v-for="grp in rootGroups" :key="grp.rootId" class="grp-box" :class="{ current: grp.isCurrent }">
        <div class="grp-head" @click="toggleGroup(grp.rootId)">
          <div class="grp-title">
            <span>{{ collapsed[grp.rootId] ? '▸' : '▾' }}</span>
            <strong>{{ grp.rootName }}</strong>
            <span v-if="grp.isCurrent" class="cur-tag">当前</span>
          </div>
          <span class="cnt-tag">{{ grp.fields.length }} 个</span>
        </div>

        <div v-if="!collapsed[grp.rootId]" class="field-list">
          <!-- 模式一：平铺表格（紧凑高效编辑，隐藏接口/公式细节） -->
          <div v-if="viewMode === 'table'" class="flat-tbl-wrap">
            <table class="flat-tbl">
              <thead>
                <tr><th class="c-center"><input type="checkbox" class="chk-sm" :disabled="!grp.isCurrent" :checked="isGrpAllSelected(grp)" title="全选当前过滤行" @change="toggleGrpSelectAll(grp)" /></th><th>中文名</th><th>Key</th><th>组件</th><th>必</th><th>状态</th><th>分区</th><th>说明</th><th></th></tr>
              </thead>
              <tbody>
                <tr
                  v-for="(f, idx) in grp.fields"
                  v-show="matchGroup(f)"
                  :key="f.key + '_' + idx"
                  :data-field-key="grp.isCurrent ? f.key : undefined"
                  :class="{ 'field-focused': grp.isCurrent && activeFocusKey === f.key }"
                  @contextmenu.prevent="copyFieldKey(f)"
                  title="右键直接复制字段 key"
                >
                  <td class="c-center"><input type="checkbox" class="chk-sm" :disabled="!grp.isCurrent" :checked="selectedKeys.includes(f.key)" title="勾选参与批量维护" @change="toggleRowSelect(f)" /></td>
                  <td><input v-model="f.label" :disabled="!grp.isCurrent" class="tbl-inp" /></td>
                  <td><input v-model="f.key" :disabled="!grp.isCurrent" class="tbl-inp mono" /></td>
                  <td>
                    <select v-model="f.uiComponent" :disabled="!grp.isCurrent" class="tbl-inp" @change="onUiCompChange(f)">
                      <option :value="undefined">默认</option>
                      <option v-for="c in ELEMENT_COMPONENT_CATALOG" :key="c.value" :value="c.value">{{ c.shortLabel }}</option>
                    </select>
                  </td>
                  <td class="c-center"><input v-model="f.required" type="checkbox" :disabled="!grp.isCurrent" class="chk-sm" /></td>
                  <td>
                    <select v-model="f.statusState" :disabled="!grp.isCurrent" class="tbl-inp">
                      <option value="confirmed">已确认</option>
                      <option value="pending_api">待接口</option>
                      <option value="pending_confirm">待确认</option>
                      <option value="deprecated">废弃</option>
                    </select>
                  </td>
                  <td><input v-model="f.group" :disabled="!grp.isCurrent" class="tbl-inp" placeholder="如:基础信息" /></td>
                  <td><input v-model="f.customNote" :disabled="!grp.isCurrent" class="tbl-inp" placeholder="备注/自定义" /></td>
                  <td>
                    <template v-if="grp.isCurrent">
                      <button class="mv-btn" :disabled="idx === 0" title="上移字段" @click="moveField(idx, -1)">↑</button>
                      <button class="mv-btn" :disabled="idx === grp.fields.length - 1" title="下移字段" @click="moveField(idx, 1)">↓</button>
                      <button class="del-btn" @click="removeField(f.key)">✕</button>
                    </template>
                    <button v-else class="copy-field-btn" @click="copyToCurrent(f)">+</button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- 模式二：卡片详情（含完整外部接口 apiSource 与公式 computeSpec） -->
          <template v-else>
            <div
              v-for="(f, idx) in grp.fields"
              :key="f.key + '_' + idx"
              :data-field-key="grp.isCurrent ? f.key : undefined"
              class="field-item"
              :class="{ 'field-focused': grp.isCurrent && activeFocusKey === f.key }"
              @contextmenu.prevent="copyFieldKey(f)"
              title="右键直接复制字段 key"
            >
              <div class="row-top">
                <input v-model="f.label" placeholder="中文名" :disabled="!grp.isCurrent" />
                <input v-model="f.key" placeholder="英文字段名" :disabled="!grp.isCurrent" />
                <div v-if="grp.isCurrent" class="f-ops">
                  <button class="mv-btn" :disabled="idx === 0" title="上移字段" @click="moveField(idx, -1)">↑</button>
                  <button class="mv-btn" :disabled="idx === grp.fields.length - 1" title="下移字段" @click="moveField(idx, 1)">↓</button>
                  <button class="save-one-btn" title="保存该字段到复用库" @click="saveSingleAsPreset(f)">☆</button>
                  <button class="del-btn" @click="removeField(f.key)">✕</button>
                </div>
                <button v-else class="copy-field-btn" title="复制到当前页" @click="copyToCurrent(f)">+引用</button>
              </div>
              <template v-if="grp.isCurrent">
                <div class="row-2">
                  <select v-model="f.type">
                    <option value="string">string</option>
                    <option value="decimal">decimal</option>
                    <option value="enum">enum</option>
                    <option value="date">date</option>
                    <option value="boolean">boolean</option>
                    <option value="array">array</option>
                  </select>
                  <select v-model="f.uiComponent" @change="onUiCompChange(f)">
                    <option :value="undefined">组件: 默认输入</option>
                    <option v-for="c in ELEMENT_COMPONENT_CATALOG" :key="c.value" :value="c.value">{{ c.label }}</option>
                  </select>
                </div>
                <FieldUiPropsEditor v-if="f.uiComponent && f.uiComponent !== 'custom'" :field="f" :project-dicts="projectDicts" />
                <input v-if="f.uiComponent === 'custom'" v-model="f.customNote" class="custom-note-inp" placeholder="自定义组件开发说明" />
                <input v-model="f.interaction" placeholder="交互说明" />
                <div class="row-2">
                  <select v-model="f.statusState">
                    <option value="confirmed">状态: 已确认</option><option value="pending_api">状态: 待补接口</option>
                    <option value="pending_confirm">状态: 待确认</option><option value="deprecated">状态: 已废弃</option>
                  </select>
                  <select v-model="f.sourceType" @change="onSourceTypeChange(f)">
                    <option value="user_input">来源: 手动录入</option><option value="external_api">来源: 外部接口</option>
                    <option value="pending_confirm">来源: 待确认来源</option><option value="computed">来源: 计算生成</option>
                  </select>
                </div>

                <div v-if="f.sourceType === 'external_api'" class="spec-box">
                  <div class="spec-title">外部接口契约 (apiSource)</div>
                  <div class="row-method">
                    <select :value="f.apiSource?.method || 'GET'" @change="ensureApi(f).method = ($event.target as HTMLSelectElement).value as 'GET' | 'POST'">
                      <option value="GET">GET</option><option value="POST">POST</option>
                    </select>
                    <input :value="f.apiSource?.endpoint || ''" placeholder="接口路径如 /api/org/addorg" @input="ensureApi(f).endpoint = ($event.target as HTMLInputElement).value" />
                  </div>
                  <div class="row-2">
                    <input :value="f.apiSource?.valuePath || ''" placeholder="取值路径如 data.orgName" @input="ensureApi(f).valuePath = ($event.target as HTMLInputElement).value" />
                    <select :value="f.apiSource?.trigger || 'on_load'" @change="ensureApi(f).trigger = ($event.target as HTMLSelectElement).value as any">
                      <option value="on_load">加载时触发</option><option value="on_search">检索时触发</option><option value="on_change">联动变更触发</option>
                    </select>
                  </div>
                  <input :value="(f.apiSource?.dependsOn || []).join(',')" placeholder="依赖字段 key（逗号分隔）" @input="ensureApi(f).dependsOn = splitKeys($event)" />
                </div>

                <div v-else-if="f.sourceType === 'computed'" class="spec-box computed">
                  <div class="spec-title">公式计算契约 (computeSpec)</div>
                  <input :value="f.computeSpec?.expression || ''" placeholder="计算公式如 contract_amount - paid_amount" @input="ensureCompute(f).expression = ($event.target as HTMLInputElement).value" />
                  <input :value="(f.computeSpec?.dependsOn || []).join(',')" placeholder="依赖字段 key（逗号分隔）" @input="ensureCompute(f).dependsOn = splitKeys($event)" />
                  <div class="row-2">
                    <input type="number" min="0" max="6" :value="f.computeSpec?.precision ?? 2" placeholder="小数精度" @input="ensureCompute(f).precision = Number(($event.target as HTMLInputElement).value)" />
                    <label class="chk"><input type="checkbox" :checked="f.computeSpec?.readonly ?? true" @change="ensureCompute(f).readonly = ($event.target as HTMLInputElement).checked" />前端只读</label>
                  </div>
                </div>

                <div class="row-2">
                  <input v-model="f.statusNote" placeholder="状态说明备注" />
                  <div class="hdr-ops">
                    <label class="chk"><input v-model="f.required" type="checkbox" />必填</label>
                    <label class="chk" title="仅新建态可填，编辑态自动锁定只读"><input v-model="f.editableOnCreateOnly" type="checkbox" />仅新增可改</label>
                  </div>
                </div>
              </template>
            </div>
          </template>
          <div v-if="!grp.fields.length" class="empty-grp">暂无字段</div>
        </div>
      </div>
    </div>

    <FieldWideTableModal
      v-if="showWideModal && entity"
      :fields="entity.fields"
      :blocks="blocks || []"
      @close="showWideModal = false"
      @add-field="addField"
      @remove-field="removeField"
      @move-field="moveField"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import type { ApiSourceSpec, ComputeSpec, EntityField, FieldStatusState, PdeBlock, PdeSchema } from '../../types/pde';
import type { ProjectDictItem } from '../../api/pdeDictClient';
import { deleteReusablePreset, listReusablePresets, saveReusablePreset, type ReusableFieldPreset } from '../../utils/reusableFields';
import { ELEMENT_COMPONENT_CATALOG, getComponentMeta } from '../../data/elementComponentCatalog';
import FieldUiPropsEditor from './FieldUiPropsEditor.vue';
import FieldBatchToolbar from './FieldBatchToolbar.vue';
import FieldWideTableModal from './FieldWideTableModal.vue';

const props = defineProps<{
  entity?: PdeSchema['domainModel']['entities'][0];
  pages?: PdeSchema[];
  currentPage?: PdeSchema;
  blocks?: PdeBlock[];
  focusedFieldKey?: string;
  focusSeq?: number;
  canSyncParent?: boolean;
  projectDicts?: ProjectDictItem[];
}>();

defineEmits<{ syncFromParent: [] }>();

const viewMode = ref<'card' | 'table'>('card');
const showWideModal = ref(false);
// 002b: 分区筛选（"" 为全部）与多选批量维护
const activeGroupFilter = ref('');
const selectedKeys = ref<string[]>([]);
const onUiCompChange = (f: EntityField) => {
  const meta = getComponentMeta(f.uiComponent);
  if (!meta) return;
  f.type = meta.defaultDataType;
  if (meta.defaultProps && !f.uiProps) {
    f.uiProps = JSON.parse(JSON.stringify(meta.defaultProps));
  }
};
const groupListRef = ref<HTMLElement | null>(null);
const activeFocusKey = ref('');
const collapsed = reactive<Record<string, boolean>>({});
const reusableList = ref<ReusableFieldPreset[]>([]);
const showReuseBox = ref(false);
const copyToast = ref('');
const copyFieldKey = async (f: EntityField) => {
  try {
    await navigator.clipboard.writeText(f.key);
  } catch {
    const ta = document.createElement('textarea');
    ta.value = f.key;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    document.body.removeChild(ta);
  }
  copyToast.value = `📋 已复制字段 key: ${f.key} (${f.label})`;
  setTimeout(() => { if (copyToast.value.includes(f.key)) copyToast.value = ''; }, 2200);
};

const refreshPresets = () => { reusableList.value = listReusablePresets(); };
onMounted(() => { refreshPresets(); window.addEventListener('pde-reusable-updated', refreshPresets); });
onUnmounted(() => { window.removeEventListener('pde-reusable-updated', refreshPresets); });

const findRootId = (page: PdeSchema, all: PdeSchema[]): string => {
  let cur: PdeSchema | undefined = page;
  const seen = new Set<string>();
  while (cur?.meta.parentPageId && !seen.has(cur.meta.pageId)) {
    seen.add(cur.meta.pageId);
    const parent = all.find((p) => p.meta.pageId === cur!.meta.parentPageId);
    if (!parent) break;
    cur = parent;
  }
  return cur?.meta.pageId || page.meta.pageId;
};

const rootGroups = computed(() => {
  const all = props.pages || (props.currentPage ? [props.currentPage] : []);
  const curRootId = props.currentPage ? findRootId(props.currentPage, all) : '';
  const roots = all.filter((p) => !p.meta.parentPageId);
  const groups = (roots.length ? roots : all).map((r) => {
    const isCurrent = r.meta.pageId === curRootId;
    const fields = isCurrent && props.entity ? props.entity.fields : (r.domainModel.entities[0]?.fields || []);
    return { rootId: r.meta.pageId, rootName: r.meta.pageName, isCurrent, fields };
  });
  return groups.sort((a, b) => (a.isCurrent === b.isCurrent ? 0 : a.isCurrent ? -1 : 1));
});

watch(
  rootGroups,
  (list) => {
    for (const g of list) {
      if (collapsed[g.rootId] === undefined) collapsed[g.rootId] = !g.isCurrent;
    }
  },
  { immediate: true },
);

// 点击画布字段时，自动展开当前分组并平滑滚动定位到对应字段行/卡片
watch(
  () => [props.focusedFieldKey, props.focusSeq],
  async () => {
    const key = props.focusedFieldKey;
    if (!key) return;
    const curGrp = rootGroups.value.find((g) => g.isCurrent);
    if (curGrp) collapsed[curGrp.rootId] = false;
    activeFocusKey.value = key;
    await nextTick();
    const el = groupListRef.value?.querySelector(`[data-field-key="${CSS.escape(key)}"]`);
    el?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  },
  { immediate: true },
);

const toggleGroup = (id: string) => { collapsed[id] = !collapsed[id]; };

// ===== 002b: 分区筛选胶囊 + 批量维护逻辑 =====
const allGroupNames = computed(() => {
  const set = new Set<string>();
  for (const g of rootGroups.value) for (const f of g.fields) set.add(f.group || '未分组');
  const names = [...set];
  if (!names.includes('未分组')) names.push('未分组');
  return names;
});
const matchGroup = (f: EntityField) => !activeGroupFilter.value || (f.group || '未分组') === activeGroupFilter.value;
const toggleRowSelect = (f: EntityField) => {
  const i = selectedKeys.value.indexOf(f.key);
  if (i >= 0) selectedKeys.value.splice(i, 1);
  else selectedKeys.value.push(f.key);
};
const isGrpAllSelected = (grp: { fields: EntityField[] }) => {
  const vis = grp.fields.filter(matchGroup);
  return vis.length > 0 && vis.every((f) => selectedKeys.value.includes(f.key));
};
const toggleGrpSelectAll = (grp: { fields: EntityField[] }) => {
  const vis = grp.fields.filter(matchGroup);
  if (isGrpAllSelected(grp)) {
    const keys = new Set(vis.map((f) => f.key));
    selectedKeys.value = selectedKeys.value.filter((k) => !keys.has(k));
    return;
  }
  for (const f of vis) if (!selectedKeys.value.includes(f.key)) selectedKeys.value.push(f.key);
};
const flashToast = (msg: string) => {
  copyToast.value = msg;
  setTimeout(() => { if (copyToast.value === msg) copyToast.value = ''; }, 2200);
};
const batchSetGroup = (group: string) => {
  let n = 0;
  for (const f of props.entity?.fields || []) {
    if (!selectedKeys.value.includes(f.key)) continue;
    if (group === '未分组') delete f.group;
    else f.group = group;
    n++;
  }
  flashToast(`已为 ${n} 个字段设置分区「${group}」`);
};
const batchSetStatus = (status: FieldStatusState) => {
  let n = 0;
  for (const f of props.entity?.fields || []) {
    if (selectedKeys.value.includes(f.key)) { f.statusState = status; n++; }
  }
  flashToast(`已批量修改 ${n} 个字段状态`);
};
const batchSetRequired = (val: boolean) => {
  let n = 0;
  for (const f of props.entity?.fields || []) {
    if (selectedKeys.value.includes(f.key)) { f.required = val; n++; }
  }
  flashToast(`已批量${val ? '设为必填' : '设为选填'} ${n} 个字段`);
};
const clearSelection = () => { selectedKeys.value = []; };
const BLOCK_FIELD_PROP: Record<string, 'fields' | 'formFields' | 'columns' | 'displayFields'> = {
  FilterBar: 'fields',
  FormSection: 'formFields',
  DataTable: 'columns',
  DetailCard: 'displayFields',
};
const batchBindToBlock = (blockId: string) => {
  const blk = (props.blocks || []).find((b) => b.id === blockId);
  const prop = blk ? BLOCK_FIELD_PROP[blk.type] : undefined;
  if (!blk || !prop || !selectedKeys.value.length) return;
  const arr: string[] = Array.isArray(blk.props[prop]) ? [...blk.props[prop]] : [];
  const bound = new Set(arr);
  let added = 0;
  for (const f of props.entity?.fields || []) {
    if (!selectedKeys.value.includes(f.key) || bound.has(f.key)) continue;
    arr.push(f.key);
    bound.add(f.key);
    added++;
  }
  blk.props[prop] = arr;
  flashToast(added ? `已批量绑定 ${added} 个字段到「${blk.title}」` : '所选字段均已绑定，无新增');
};
// 页面/实体切换或视图模式切换时清空批量选择与分区过滤
watch([() => props.currentPage, () => props.entity, viewMode], () => {
  selectedKeys.value = [];
  activeGroupFilter.value = '';
});
const ensureApi = (f: EntityField): ApiSourceSpec => {
  if (!f.apiSource) f.apiSource = { method: 'GET', endpoint: '', valuePath: '', trigger: 'on_load', dependsOn: [] };
  return f.apiSource;
};
const ensureCompute = (f: EntityField): ComputeSpec => {
  if (!f.computeSpec) f.computeSpec = { expression: '', dependsOn: [], precision: 2, readonly: true };
  return f.computeSpec;
};
const onSourceTypeChange = (f: EntityField) => {
  if (f.sourceType === 'external_api') ensureApi(f);
  if (f.sourceType === 'computed') ensureCompute(f);
};
const splitKeys = (e: Event) => (e.target as HTMLInputElement).value.split(',').map((s) => s.trim()).filter(Boolean);
const removeField = (key: string) => { if (props.entity) props.entity.fields = props.entity.fields.filter((f) => f.key !== key); };
const copyToCurrent = (f: EntityField) => {
  if (!props.entity || props.entity.fields.some((x) => x.key === f.key)) return;
  props.entity.fields.push(JSON.parse(JSON.stringify(f)));
};
const saveSingleAsPreset = (f: EntityField) => {
  const name = prompt('保存单个复用字段名称：', f.label || f.key);
  if (name !== null) saveReusablePreset(name, [f]);
};
const saveAllAsPreset = () => {
  if (!props.entity?.fields.length) return;
  const name = prompt('保存整组复用字段集名称：', `${props.currentPage?.meta.pageName || '页面'}字段集`);
  if (name !== null) saveReusablePreset(name, props.entity.fields);
};
const applyReusablePreset = (rp: ReusableFieldPreset) => {
  if (!props.entity) return;
  for (const f of rp.fields) {
    if (!props.entity.fields.some((x) => x.key === f.key)) props.entity.fields.push(JSON.parse(JSON.stringify(f)));
  }
};
const removePreset = (id: string) => { reusableList.value = deleteReusablePreset(id); };
const addField = () => props.entity?.fields.unshift({
  key: `field_${Date.now().toString().slice(-3)}`, label: '新字段', type: 'string', required: false,
  interaction: '待补充交互', sourceType: 'pending_confirm', statusState: 'pending_confirm', statusNote: '等待确认',
});
const moveField = (idx: number, delta: -1 | 1) => {
  const next = idx + delta;
  if (!props.entity || next < 0 || next >= props.entity.fields.length) return;
  const arr = props.entity.fields;
  [arr[idx], arr[next]] = [arr[next], arr[idx]];
};
</script>

<style scoped>
.dm-copy-toast { position: fixed; right: 24px; bottom: 20px; z-index: 80; background: #0f172a; color: #38bdf8; border: 1px solid #38bdf8; padding: 6px 12px; border-radius: 6px; font-size: 12px; box-shadow: 0 6px 16px rgba(0,0,0,.22); }
.panel-card { display: flex; flex-direction: column; gap: 8px; font-size: 12px; flex: 1; min-height: 0; }
.panel-header { display: flex; justify-content: space-between; align-items: center; font-weight: 700; gap: 6px; }
.mode-switch { display: inline-flex; border: 1px solid #cbd5e1; border-radius: 5px; overflow: hidden; }
.mode-switch button { border: none; background: #fff; padding: 2px 7px; font-size: 11px; cursor: pointer; color: #475569; }
.mode-switch button.active { background: #2563eb; color: #fff; font-weight: 600; }
.sync-parent-btn { border: 1px solid #93c5fd; background: #eff6ff; color: #1d4ed8; border-radius: 4px; padding: 2px 7px; font-size: 11px; cursor: pointer; }
.wide-btn { border: 1px solid #cbd5e1; background: #fff; color: #475569; border-radius: 4px; padding: 2px 7px; font-size: 11px; cursor: pointer; }
.add-btn { padding: 3px 8px; background: #2563eb; color: #fff; border: none; border-radius: 4px; cursor: pointer; font-size: 11px; }
.group-list { display: flex; flex-direction: column; gap: 8px; flex: 1; min-height: 0; overflow-y: auto; padding-right: 2px; }
.grp-box { border: 1px solid #cbd5e1; border-radius: 8px; background: #fff; flex-shrink: 0; }
.grp-box.current { border-color: #93c5fd; }
.grp-head { display: flex; justify-content: space-between; align-items: center; padding: 7px 10px; background: #f8fafc; cursor: pointer; font-size: 12px; }
.grp-box.current .grp-head { background: #eff6ff; }
.grp-title { display: flex; align-items: center; gap: 6px; }
.cur-tag { font-size: 10px; padding: 1px 6px; border-radius: 999px; background: #2563eb; color: #fff; }
.cnt-tag { font-size: 11px; color: #64748b; }
.field-list { display: flex; flex-direction: column; gap: 8px; padding: 8px; }
.flat-tbl-wrap { overflow-x: auto; }
.flat-tbl { width: 100%; border-collapse: collapse; font-size: 11px; }
.flat-tbl th, .flat-tbl td { border-bottom: 1px solid #e2e8f0; padding: 4px 3px; text-align: left; }
.flat-tbl th { background: #f8fafc; color: #475569; font-weight: 600; white-space: nowrap; }
.flat-tbl tr.field-focused { background: #fef3c7 !important; outline: 1px solid #f59e0b; }
.tbl-inp { width: 100%; min-width: 54px; padding: 3px 4px; border: 1px solid #cbd5e1; border-radius: 3px; font-size: 11px; background: #fff; }
.tbl-inp.mono { font-family: monospace; }
.c-center { text-align: center !important; }
.chk-sm { width: auto; }
.field-item { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px; display: flex; flex-direction: column; gap: 6px; }
.field-item.field-focused { border: 2px solid #f59e0b; background: #fffbeb; }
.row-top { display: grid; grid-template-columns: 1fr 1fr auto; gap: 4px; align-items: center; }
.row-method { display: grid; grid-template-columns: 74px 1fr; gap: 4px; }
.row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; align-items: center; }
.spec-box { background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 5px; padding: 6px; display: flex; flex-direction: column; gap: 5px; }
.spec-box.computed { background: #f0fdf4; border-color: #bbf7d0; }
.spec-title { font-size: 10px; font-weight: 700; color: #1e40af; }
.spec-box.computed .spec-title { color: #166534; }
.custom-note-inp { border-color: #f59e0b !important; background: #fffbeb !important; color: #92400e; }
input, select { width: 100%; padding: 4px 6px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 11px; background: #fff; }
.del-btn { border: none; background: transparent; color: #ef4444; cursor: pointer; padding: 0 4px; }
.mv-btn { border: 1px solid #cbd5e1; background: #fff; color: #2563eb; border-radius: 4px; cursor: pointer; padding: 0 5px; font-size: 11px; }
.mv-btn:disabled { opacity: 0.35; cursor: not-allowed; }
.copy-field-btn { border: 1px solid #cbd5e1; background: #fff; color: #2563eb; border-radius: 4px; padding: 2px 6px; font-size: 10px; cursor: pointer; }
.chk { display: flex; align-items: center; gap: 4px; font-size: 11px; }
.chk input { width: auto; }
.empty-grp { font-size: 11px; color: #94a3b8; text-align: center; padding: 6px; }
.hdr-ops, .f-ops, .reuse-actions { display: flex; align-items: center; gap: 4px; }
.reuse-btn, .save-one-btn { border: 1px solid #f59e0b; background: #fffbeb; color: #b45309; border-radius: 4px; padding: 2px 6px; font-size: 11px; cursor: pointer; }
.reuse-box { border: 1px solid #fcd34d; background: #fffbeb; border-radius: 8px; padding: 6px 8px; display: flex; flex-direction: column; gap: 6px; flex-shrink: 0; }
.reuse-head { display: flex; justify-content: space-between; align-items: center; cursor: pointer; font-size: 12px; color: #92400e; }
.reuse-items { display: flex; flex-direction: column; gap: 5px; max-height: 140px; overflow-y: auto; }
.reuse-row { display: flex; justify-content: space-between; align-items: center; background: #fff; border: 1px solid #fde68a; border-radius: 5px; padding: 5px 7px; gap: 6px; }
.reuse-info { display: flex; flex-direction: column; min-width: 0; }
.reuse-info small { color: #64748b; font-size: 10px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.grp-filter-bar { display: flex; align-items: center; flex-wrap: wrap; gap: 4px; flex-shrink: 0; }
.gf-label { font-size: 11px; color: #64748b; }
.fpill { border: 1px solid #cbd5e1; background: #fff; color: #475569; border-radius: 999px; padding: 2px 9px; font-size: 11px; cursor: pointer; }
.fpill.active { background: #2563eb; color: #fff; border-color: #2563eb; font-weight: 600; }
</style>
