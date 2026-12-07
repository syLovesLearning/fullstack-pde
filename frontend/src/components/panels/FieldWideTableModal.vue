<template>
  <div class="fwt-mask" @click.self="emit('close')">
    <div class="fwt-modal">
      <div class="fwt-head">
        <strong>⤢ 宽屏字段编辑（{{ fields.length }} 个字段）</strong>
        <div class="fwt-hops">
          <button v-if="!readOnly" class="fwt-add" @click="emit('addField')">+ 新增字段</button>
          <button class="fwt-x" @click="emit('close')">✕ 关闭</button>
        </div>
      </div>
      <div class="fwt-filter">
        <span class="fwt-fl">分区：</span>
        <button class="fwt-pill" :class="{ active: !activeGroupFilter }" @click="activeGroupFilter = ''">全部</button>
        <button v-for="g in groupNames" :key="g" class="fwt-pill" :class="{ active: activeGroupFilter === g }" @click="activeGroupFilter = activeGroupFilter === g ? '' : g">{{ g }}</button>
      </div>
      <FieldBatchToolbar :selected-count="selectedKeys.length" :blocks="blocks || []" :group-suggestions="groupNames"
        @set-group="batchSetGroup" @set-status="batchSetStatus" @set-required="batchSetRequired"
        @bind-to-block="batchBindToBlock" @clear-selection="selectedKeys = []" />
      <div class="fwt-body">
        <table class="fwt-tbl">
          <thead>
            <tr>
              <th class="cc"><input type="checkbox" class="chk-sm" :checked="allSelected" title="全选当前过滤行" @change="toggleAll" /></th>
              <th>分区</th><th>中文名</th><th>Key</th><th>类型</th><th>组件</th><th class="cc">必填</th><th>状态</th><th>说明</th><th>排序 / 删除</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in visibleRows" :key="row.f.key + '_' + row.idx">
              <td class="cc"><input type="checkbox" class="chk-sm" :checked="selectedKeys.includes(row.f.key)" title="勾选参与批量维护" @change="toggleRow(row.f.key)" /></td>
              <td><input v-model="row.f.group" class="wt-inp" placeholder="如:基础信息" :disabled="readOnly" /></td>
              <td><input v-model="row.f.label" class="wt-inp" :disabled="readOnly" /></td>
              <td><input v-model="row.f.key" class="wt-inp mono" :disabled="readOnly" /></td>
              <td>
                <select v-model="row.f.type" class="wt-inp" :disabled="readOnly">
                  <option value="string">string</option><option value="decimal">decimal</option><option value="enum">enum</option><option value="date">date</option><option value="boolean">boolean</option><option value="array">array</option>
                </select>
              </td>
              <td>
                <select v-model="row.f.uiComponent" class="wt-inp" :disabled="readOnly" @change="onUiCompChange(row.f)">
                  <option :value="undefined">默认</option>
                  <option v-for="c in ELEMENT_COMPONENT_CATALOG" :key="c.value" :value="c.value">{{ c.shortLabel }}</option>
                </select>
              </td>
              <td class="cc"><input v-model="row.f.required" type="checkbox" class="chk-sm" :disabled="readOnly" /></td>
              <td>
                <select v-model="row.f.statusState" class="wt-inp" :disabled="readOnly">
                  <option value="confirmed">已确认</option><option value="pending_api">待接口</option><option value="pending_confirm">待确认</option><option value="deprecated">废弃</option>
                </select>
              </td>
              <td><input v-model="row.f.customNote" class="wt-inp" placeholder="备注/自定义" :disabled="readOnly" /></td>
              <td v-if="!readOnly" class="ops">
                <button class="mv" :disabled="row.idx === 0" title="上移字段" @click="emit('moveField', row.idx, -1)">↑</button>
                <button class="mv" :disabled="row.idx === fields.length - 1" title="下移字段" @click="emit('moveField', row.idx, 1)">↓</button>
                <button class="del" title="删除字段" @click="emit('removeField', row.f.key)">✕</button>
              </td>
              <td v-else class="ops"><span class="ro-tag">只读</span></td>
            </tr>
          </tbody>
        </table>
        <div v-if="!visibleRows.length" class="fwt-empty">当前分区暂无字段</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import type { EntityField, FieldStatusState, PdeBlock } from '../../types/pde';
import { ELEMENT_COMPONENT_CATALOG, getComponentMeta } from '../../data/elementComponentCatalog';
import FieldBatchToolbar from './FieldBatchToolbar.vue';

const props = defineProps<{ fields: EntityField[]; readOnly?: boolean; blocks?: PdeBlock[] }>();
const emit = defineEmits<{ (e: 'close'): void; (e: 'addField'): void; (e: 'removeField', key: string): void; (e: 'moveField', idx: number, delta: -1 | 1): void }>();

// 002d: 宽屏弹窗内分区过滤 + 多选批量维护（直接改写字段对象，事件契约保持最小）
const activeGroupFilter = ref('');
const selectedKeys = ref<string[]>([]);
const groupNames = computed(() => {
  const set = new Set<string>();
  for (const f of props.fields) set.add(f.group || '未分组');
  const names = [...set];
  if (!names.includes('未分组')) names.push('未分组');
  return names;
});
const visibleRows = computed(() =>
  props.fields.map((f, idx) => ({ f, idx })).filter(({ f }) => !activeGroupFilter.value || (f.group || '未分组') === activeGroupFilter.value),
);
const toggleRow = (key: string) => {
  const i = selectedKeys.value.indexOf(key);
  if (i >= 0) selectedKeys.value.splice(i, 1); else selectedKeys.value.push(key);
};
const allSelected = computed(() => visibleRows.value.length > 0 && visibleRows.value.every((r) => selectedKeys.value.includes(r.f.key)));
const toggleAll = () => {
  const keys = visibleRows.value.map((r) => r.f.key);
  if (allSelected.value) {
    const ks = new Set(keys);
    selectedKeys.value = selectedKeys.value.filter((k) => !ks.has(k));
    return;
  }
  for (const k of keys) if (!selectedKeys.value.includes(k)) selectedKeys.value.push(k);
};
const pickSelected = () => props.fields.filter((f) => selectedKeys.value.includes(f.key));
const batchSetGroup = (group: string) => {
  for (const f of pickSelected()) { if (group === '未分组') delete f.group; else f.group = group; }
};
const batchSetStatus = (status: FieldStatusState) => { for (const f of pickSelected()) f.statusState = status; };
const batchSetRequired = (val: boolean) => { for (const f of pickSelected()) f.required = val; };
const BLOCK_FIELD_PROP: Record<string, 'fields' | 'formFields' | 'columns' | 'displayFields'> = {
  FilterBar: 'fields', FormSection: 'formFields', DataTable: 'columns', DetailCard: 'displayFields',
};
const batchBindToBlock = (blockId: string) => {
  const blk = (props.blocks || []).find((b) => b.id === blockId);
  const prop = blk ? BLOCK_FIELD_PROP[blk.type] : undefined;
  if (!blk || !prop) return;
  const arr: string[] = Array.isArray(blk.props[prop]) ? [...blk.props[prop]] : [];
  const bound = new Set(arr);
  for (const f of pickSelected()) {
    if (!bound.has(f.key)) { arr.push(f.key); bound.add(f.key); }
  }
  blk.props[prop] = arr;
};
const onUiCompChange = (f: EntityField) => {
  const meta = getComponentMeta(f.uiComponent);
  if (!meta) return;
  f.type = meta.defaultDataType;
  if (meta.defaultProps && !f.uiProps) f.uiProps = JSON.parse(JSON.stringify(meta.defaultProps));
};
</script>

<style scoped>
.fwt-mask { position: fixed; inset: 0; z-index: 900; background: rgba(15, 23, 42, 0.45); display: flex; align-items: center; justify-content: center; }
.fwt-modal { width: 88vw; height: 82vh; background: #fff; border-radius: 12px; box-shadow: 0 18px 48px rgba(0, 0, 0, 0.28); display: flex; flex-direction: column; gap: 8px; padding: 14px 16px; font-size: 12px; }
.fwt-head { display: flex; justify-content: space-between; align-items: center; }
.fwt-hops { display: flex; gap: 6px; }
.fwt-add { padding: 3px 9px; background: #2563eb; color: #fff; border: none; border-radius: 4px; cursor: pointer; font-size: 11px; }
.fwt-x { padding: 3px 9px; border: 1px solid #cbd5e1; background: #fff; border-radius: 4px; cursor: pointer; font-size: 11px; }
.fwt-filter { display: flex; align-items: center; flex-wrap: wrap; gap: 4px; }
.fwt-fl { color: #64748b; }
.fwt-pill { border: 1px solid #cbd5e1; background: #fff; color: #475569; border-radius: 999px; padding: 2px 9px; font-size: 11px; cursor: pointer; }
.fwt-pill.active { background: #2563eb; color: #fff; border-color: #2563eb; font-weight: 600; }
.fwt-body { flex: 1; min-height: 0; overflow: auto; border: 1px solid #e2e8f0; border-radius: 8px; }
.fwt-tbl { width: 100%; border-collapse: collapse; font-size: 12px; }
.fwt-tbl th, .fwt-tbl td { border-bottom: 1px solid #e2e8f0; padding: 5px 6px; text-align: left; }
.fwt-tbl th { background: #f8fafc; color: #475569; font-weight: 600; position: sticky; top: 0; white-space: nowrap; z-index: 1; }
.cc { text-align: center !important; }
.wt-inp { width: 100%; min-width: 64px; padding: 3px 5px; border: 1px solid #cbd5e1; border-radius: 3px; font-size: 12px; background: #fff; }
.wt-inp.mono { font-family: monospace; }
.chk-sm { width: auto; }
.ops { white-space: nowrap; }
.mv { border: 1px solid #cbd5e1; background: #fff; color: #2563eb; border-radius: 4px; cursor: pointer; padding: 0 5px; font-size: 11px; }
.mv:disabled { opacity: 0.35; cursor: not-allowed; }
.del { border: none; background: transparent; color: #ef4444; cursor: pointer; padding: 0 4px; }
.ro-tag { color: #94a3b8; font-size: 11px; }
.fwt-empty { text-align: center; color: #94a3b8; padding: 16px; }
</style>
