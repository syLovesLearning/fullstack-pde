<template>
  <div class="canvas-wrap">
    <div class="runtime-bar">
      <label class="rt-toggle">
        <input type="checkbox" v-model="interactiveMode" />
        <span>⚡ 交互预览模式（测试输入框联动与按钮动作）</span>
      </label>
      <span v-if="runtimeToast" class="rt-toast">{{ runtimeToast }}</span>
    </div>
    <div ref="containerRef" class="admin-grid" :style="gridStyle">
    <div
      v-for="blk in blocks"
      :key="blk.id"
      class="grid-block"
      :class="{ selected: blk.id === selectedId, 'ai-changed': highlightBlockIds?.includes(blk.id) }"
      :style="getBlockStyle(blk)"
      @mousedown="startDrag($event, blk)"
      @click.stop="$emit('select', blk.id)"
    >
      <div class="block-header">
        <span>[{{ blk.type }}] {{ blk.title }} <em v-if="highlightBlockIds?.includes(blk.id)" class="ai-badge">AI 已改</em></span>
        <div class="hdr-ops"><button class="cite-btn" title="引用该模块到 AI 对话并附带 JSON" @mousedown.stop @click.stop="$emit('cite', blk)">引用</button><button class="del-btn" @mousedown.stop @click.stop="$emit('remove', blk.id)">✕</button></div>
      </div>
      <div class="block-body">
        <div v-if="blk.type === 'ButtonBar'" class="btn-bar-preview">
          <span v-for="btn in blk.props.buttons || []" :key="btn.id" class="demo-btn clickable-btn" :class="btn.variant" @click.stop="handlePreviewButton(btn)">
            {{ btn.label }} <small v-if="btn.confirmRequired">(确认)</small>
          </span>
        </div>
        <div v-else-if="blk.type === 'FilterBar'" class="mock-filter">
          <div v-for="f in blk.props.fields || blk.props.filterFields || []" :key="f" class="filter-item clickable-field" @click.stop="$emit('select-field', f, blk.id)" @contextmenu.prevent.stop="copyFieldKey(f)" title="左键定位契约 / 右键复制字段 key">
            <span class="filter-lbl">{{ getFieldLabel(f) }}</span>
            <input class="filter-inp" :value="runtimeForm[f] ?? ''" :placeholder="`请输入${getFieldLabel(f)}`" :readonly="!interactiveMode" @input="onRuntimeFieldInput(f, ($event.target as HTMLInputElement).value, 'onChange')" @blur="onRuntimeFieldInput(f, runtimeForm[f], 'onBlur')" @keyup.enter="onRuntimeFieldInput(f, runtimeForm[f], 'onEnter')" />
          </div>
          <div class="filter-actions">
            <span v-for="(a, idx) in blk.props.actions || ['查询', '重置']" :key="a" class="filter-btn" :class="{ primary: idx === 0 }">{{ a }}</span>
          </div>
        </div>
        <table v-else-if="blk.type === 'DataTable'" class="mock-table">
          <thead>
            <tr>
              <th v-if="(blk.props.rowActions || []).length">操作</th>
              <th v-for="c in blk.props.columns" :key="c" class="clickable-field" :class="{ 'ai-field-hl': highlightFieldKeys?.includes(c) }" @click.stop="$emit('select-field', c, blk.id)" @contextmenu.prevent.stop="copyFieldKey(c)" title="左键定位契约 / 右键复制字段 key">{{ getFieldLabel(c) }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, idx) in mockRows" :key="idx">
              <td v-if="(blk.props.rowActions || []).length" class="act-cell">
                <span
                  v-for="act in blk.props.rowActions"
                  :key="act.id"
                  class="tbl-btn"
                  :class="act.variant || 'default'"
                >{{ act.label }}</span>
              </td>
              <td v-for="c in blk.props.columns" :key="c">
                <span>{{ row[c] ?? '-' }}</span>
                <span
                  v-for="cb in blk.props.columnButtons?.[c] || []"
                  :key="cb.id"
                  class="tbl-btn"
                  :class="cb.variant || 'default'"
                >{{ cb.label }}</span>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-else-if="blk.type === 'FormSection'" class="form-preview">
          <div class="form-grid" :style="{ gridTemplateColumns: `repeat(${blk.props.columns || 2}, 1fr)` }">
            <div v-for="fk in blk.props.formFields" :key="fk" class="form-cell clickable-field" :class="{ 'full-span': getFieldObj(fk)?.uiComponent === 'textarea' }" @click.stop="$emit('select-field', fk, blk.id)" @contextmenu.prevent.stop="copyFieldKey(fk)" title="左键定位契约 / 右键复制字段 key">
              <label>{{ getFieldLabel(fk) }} <span v-if="isFieldRequired(fk)" class="req">*</span></label>
              <div v-if="getFieldObj(fk)?.uiComponent === 'custom'" class="mock-custom">
                ⚙ 自定义: {{ getFieldObj(fk)?.customNote || '自定义组件' }}
              </div>
              <select v-else-if="getFieldObj(fk)?.uiComponent === 'select'" disabled class="mock-select">
                <option>请选择{{ getFieldLabel(fk) }}</option>
              </select>
              <textarea v-else-if="getFieldObj(fk)?.uiComponent === 'textarea'" rows="2" :placeholder="`请输入${getFieldLabel(fk)}`" readonly class="mock-ta"></textarea>
              <div v-else-if="getFieldObj(fk)?.uiComponent === 'switch'" class="mock-switch">
                <span>◉ 是</span><span>○ 否</span>
              </div>
              <div v-else-if="getFieldObj(fk)?.uiComponent === 'upload'" class="mock-upload">
                📎 点击上传附件
              </div>
              <div v-else-if="getFieldObj(fk)?.uiComponent === 'date'" class="mock-date">
                <span>YYYY-MM-DD</span><span>📅</span>
              </div>
              <input v-else :value="interactiveMode ? (runtimeForm[fk] ?? '') : (mockRows[0]?.[fk] ?? '')" :placeholder="getFieldObj(fk)?.uiComponent === 'number' ? '请输入数字' : `请输入${getFieldLabel(fk)}`" :readonly="!interactiveMode" @input="onRuntimeFieldInput(fk, ($event.target as HTMLInputElement).value, 'onChange')" @blur="onRuntimeFieldInput(fk, runtimeForm[fk], 'onBlur')" @keyup.enter="onRuntimeFieldInput(fk, runtimeForm[fk], 'onEnter')" />
            </div>
          </div>
          <div class="form-footer"><span class="submit-mock">{{ blk.props.submitText || '提交保存' }}</span></div>
        </div>
        <div v-else-if="blk.type === 'EditableSubTable'" class="est-canvas">
          <EditableSubTable
            :readonly="!interactiveMode"
            :columns="blk.props.columns || []"
            :fields="fields"
            :model-value="getEstRows(blk)"
            :allow-add="blk.props.allowAdd"
            :allow-delete="blk.props.allowDelete"
            @update:model-value="setEstRows(blk, $event)"
            @cell-change="onEstCellChange"
          />
        </div>
        <div v-else-if="blk.type === 'StepFlow'" class="step-row">
          <span v-for="(st, i) in blk.props.steps" :key="i" class="step-pill" :class="{ active: i === (blk.props.currentStep ?? 0) }">{{ st }}</span>
        </div>
        <div v-else-if="blk.type === 'StatCards'" class="kpi-row">
          <div v-for="it in blk.props.items" :key="it.label" class="kpi-pill"><strong>{{ it.value }}</strong><span>{{ it.label }}</span></div>
        </div>
        <div v-else-if="blk.type === 'TabGroup'" class="tab-group-box">
          <div class="tg-tabs">
            <button
              v-for="tb in blk.props.tabs || []"
              :key="tb.id"
              type="button"
              class="tg-tab"
              :class="{ active: (blk.props.activeTabId || blk.props.tabs?.[0]?.id) === tb.id }"
              @mousedown.stop
              @click.stop="blk.props.activeTabId = tb.id"
            >{{ tb.label }}</button>
          </div>
          <div class="tg-body">
            <div
              v-for="sub in getActiveTabBlocks(blk)"
              :key="sub.id"
              class="tg-sub-blk"
              :class="{ selected: sub.id === selectedId, 'ai-changed': highlightBlockIds?.includes(sub.id) }"
              @mousedown.stop
              @click.stop="$emit('select', sub.id)"
            >
              <div class="tg-sub-head">
                <span class="tg-sub-title">[{{ sub.type }}] {{ sub.title }} <em v-if="highlightBlockIds?.includes(sub.id)" class="ai-badge">AI 已改</em></span>
                <div class="hdr-ops">
                  <button type="button" class="cite-btn" title="引用该模块到 AI 对话并附带 JSON" @mousedown.stop @click.stop="$emit('cite', sub)">引用</button>
                  <button type="button" class="del-btn" title="从当前 Tab 移除" @mousedown.stop @click.stop="$emit('remove', sub.id)">✕</button>
                </div>
              </div>
              <div v-if="sub.type === 'ButtonBar'" class="btn-bar-preview">
                <span v-for="btn in sub.props.buttons || []" :key="btn.id" class="demo-btn clickable-btn" :class="btn.variant" @click.stop="$emit('select', sub.id)">
                  {{ btn.label }} <small v-if="btn.confirmRequired">(确认)</small>
                </span>
              </div>
              <div v-else-if="sub.type === 'FilterBar'" class="mock-filter">
                <div v-for="f in sub.props.fields || sub.props.filterFields || []" :key="f" class="filter-item clickable-field" @click.stop="$emit('select-field', f, sub.id)" @contextmenu.prevent.stop="copyFieldKey(f)" title="左键定位契约 / 右键复制字段 key">
                  <span class="filter-lbl">{{ getFieldLabel(f) }}</span>
                  <input class="filter-inp" :value="runtimeForm[f] ?? ''" :placeholder="`请输入${getFieldLabel(f)}`" :readonly="!interactiveMode" @input="onRuntimeFieldInput(f, ($event.target as HTMLInputElement).value, 'onChange')" @blur="onRuntimeFieldInput(f, runtimeForm[f], 'onBlur')" @keyup.enter="onRuntimeFieldInput(f, runtimeForm[f], 'onEnter')" />
                </div>
                <div class="filter-actions">
                  <span v-for="(a, idx) in sub.props.actions || ['查询', '重置']" :key="a" class="filter-btn clickable-btn" :class="{ primary: idx === 0 }" @click.stop="$emit('select', sub.id)">{{ a }}</span>
                </div>
              </div>
              <table v-else-if="sub.type === 'DataTable'" class="mock-table">
                <thead>
                  <tr>
                    <th v-if="(sub.props.rowActions || []).length">操作</th>
                    <th v-for="c in sub.props.columns" :key="c" class="clickable-field" :class="{ 'ai-field-hl': highlightFieldKeys?.includes(c) }" @click.stop="$emit('select-field', c, sub.id)" @contextmenu.prevent.stop="copyFieldKey(c)" title="左键定位契约 / 右键复制字段 key">{{ getFieldLabel(c) }}</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(row, ridx) in mockRows.slice(0, 3)" :key="ridx">
                    <td v-if="(sub.props.rowActions || []).length" class="act-cell">
                      <span v-for="act in sub.props.rowActions" :key="act.id" class="tbl-btn clickable-btn" :class="act.variant || 'default'" @click.stop="$emit('select', sub.id)">{{ act.label }}</span>
                    </td>
                    <td v-for="c in sub.props.columns" :key="c">
                      <span>{{ row[c] ?? '-' }}</span>
                      <span v-for="cb in sub.props.columnButtons?.[c] || []" :key="cb.id" class="tbl-btn clickable-btn" :class="cb.variant || 'default'" @click.stop="$emit('select', sub.id)">{{ cb.label }}</span>
                    </td>
                  </tr>
                </tbody>
              </table>
              <div v-else-if="sub.type === 'FormSection'" class="form-preview">
                <div class="form-grid" :style="{ gridTemplateColumns: `repeat(${sub.props.columns || 2}, 1fr)` }">
                  <div v-for="fk in sub.props.formFields" :key="fk" class="form-cell clickable-field" :class="{ 'full-span': getFieldObj(fk)?.uiComponent === 'textarea' }" @click.stop="$emit('select-field', fk, sub.id)" @contextmenu.prevent.stop="copyFieldKey(fk)" title="左键定位契约 / 右键复制字段 key">
                    <label>{{ getFieldLabel(fk) }} <span v-if="isFieldRequired(fk)" class="req">*</span></label>
                    <div v-if="getFieldObj(fk)?.uiComponent === 'custom'" class="mock-custom">⚙ 自定义: {{ getFieldObj(fk)?.customNote || '自定义组件' }}</div>
                    <select v-else-if="getFieldObj(fk)?.uiComponent === 'select'" disabled class="mock-select"><option>请选择{{ getFieldLabel(fk) }}</option></select>
                    <textarea v-else-if="getFieldObj(fk)?.uiComponent === 'textarea'" rows="2" :placeholder="`请输入${getFieldLabel(fk)}`" readonly class="mock-ta"></textarea>
                    <div v-else-if="getFieldObj(fk)?.uiComponent === 'switch'" class="mock-switch"><span>◉ 是</span><span>○ 否</span></div>
                    <div v-else-if="getFieldObj(fk)?.uiComponent === 'upload'" class="mock-upload">📎 点击上传附件</div>
                    <div v-else-if="getFieldObj(fk)?.uiComponent === 'date'" class="mock-date"><span>YYYY-MM-DD</span><span>📅</span></div>
                    <input v-else :value="interactiveMode ? (runtimeForm[fk] ?? '') : (mockRows[0]?.[fk] ?? '')" :placeholder="getFieldObj(fk)?.uiComponent === 'number' ? '请输入数字' : `请输入${getFieldLabel(fk)}`" :readonly="!interactiveMode" @input="onRuntimeFieldInput(fk, ($event.target as HTMLInputElement).value, 'onChange')" @blur="onRuntimeFieldInput(fk, runtimeForm[fk], 'onBlur')" @keyup.enter="onRuntimeFieldInput(fk, runtimeForm[fk], 'onEnter')" />
                  </div>
                </div>
                <div class="form-footer"><span class="submit-mock clickable-btn" @click.stop="$emit('select', sub.id)">{{ sub.props.submitText || '提交保存' }}</span></div>
              </div>
              <div v-else-if="sub.type === 'StepFlow'" class="step-row">
                <span v-for="(st, i) in sub.props.steps" :key="i" class="step-pill" :class="{ active: i === (sub.props.currentStep ?? 0) }">{{ st }}</span>
              </div>
              <div v-else-if="sub.type === 'StatCards'" class="kpi-row">
                <div v-for="it in sub.props.items" :key="it.label" class="kpi-pill"><strong>{{ it.value }}</strong><span>{{ it.label }}</span></div>
              </div>
              <div v-else class="mock-detail">
                <p v-for="f in sub.props.displayFields" :key="f" class="clickable-field" :class="{ 'ai-field-hl': highlightFieldKeys?.includes(f) }" @click.stop="$emit('select-field', f, sub.id)" @contextmenu.prevent.stop="copyFieldKey(f)" title="左键定位契约 / 右键复制字段 key"><strong>{{ getFieldLabel(f) }}:</strong> {{ mockRows[0]?.[f] ?? '-' }}</p>
                <p v-if="sub.props.alertRule" class="warn">红线规则: {{ sub.props.alertRule }}</p>
              </div>
            </div>
          </div>
        </div>
        <div v-else class="mock-detail">
          <p v-for="f in blk.props.displayFields" :key="f" class="clickable-field" :class="{ 'ai-field-hl': highlightFieldKeys?.includes(f) }" @click.stop="$emit('select-field', f, blk.id)" @contextmenu.prevent.stop="copyFieldKey(f)" title="左键定位契约 / 右键复制字段 key"><strong>{{ getFieldLabel(f) }}:</strong> {{ mockRows[0]?.[f] ?? '-' }}</p>
          <p v-if="blk.props.alertRule" class="warn">红线规则: {{ blk.props.alertRule }}</p>
        </div>
      </div>
      <div class="resize-handle" title="拖拽调整宽高" @mousedown.stop="startResize($event, blk)"></div>
    </div>
  </div>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue';
import type { ActionButtonItem, EntityField, PdeBlock } from '../types/pde';
import { runButtonAction, runComputedFields, runFieldEvents, type PageRuntimeContext } from '../utils/actionRunner';
import EditableSubTable from './EditableSubTable.vue';

const props = defineProps<{ blocks: PdeBlock[]; selectedId: string; rowHeight: number; fields: EntityField[]; mockRows: Record<string, any>[]; highlightBlockIds?: string[]; highlightFieldKeys?: string[] }>();
const emit = defineEmits<{ (e: 'select', id: string): void; (e: 'remove', id: string): void; (e: 'update-grid', id: string, grid: { x: number; y: number }): void; (e: 'update-size', id: string, size: { w: number; h: number }): void; (e: 'cite', blk: PdeBlock): void; (e: 'select-field', fieldKey: string, blockId: string): void }>();

const interactiveMode = ref(false);
const runtimeToast = ref('');
const runtimeForm = reactive<Record<string, any>>({});
const runtimeFieldStates = reactive<Record<string, { visible: boolean; disabled: boolean; required: boolean }>>({});

watch(
  () => props.mockRows,
  (rows) => {
    const first = rows?.[0] || {};
    Object.keys(runtimeForm).forEach((k) => delete runtimeForm[k]);
    Object.assign(runtimeForm, JSON.parse(JSON.stringify(first)));
  },
  { immediate: true, deep: true }
);

const copyFieldKey = async (key: string) => {
  try {
    await navigator.clipboard.writeText(key);
  } catch {
    const ta = document.createElement('textarea');
    ta.value = key;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    document.body.removeChild(ta);
  }
  const label = getFieldLabel(key);
  flashRuntimeToast(`📋 已复制字段 key: ${key} (${label})`);
};

const flashRuntimeToast = (msg: string) => {
  runtimeToast.value = msg;
  setTimeout(() => {
    if (runtimeToast.value === msg) runtimeToast.value = '';
  }, 3200);
};

const buildRuntimeCtx = (): PageRuntimeContext => ({
  formState: runtimeForm,
  fieldStates: runtimeFieldStates,
  currentRow: props.mockRows?.[0] || {},
  selectedRows: props.mockRows?.slice(0, 1) || [],
  onReloadTable: () => flashRuntimeToast('[预览动作] 已触发表格数据重载'),
  onReloadOptions: (target, val) => flashRuntimeToast(`[预览联动] 刷新 ${target} 下拉选项 (参数=${val})`),
  onOpenModal: (pageKey, params) => flashRuntimeToast(`[预览弹窗] 打开子页 ${pageKey} 参数=${JSON.stringify(params)}`),
  onNavigate: (pageKey, params) => flashRuntimeToast(`[预览跳转] 路由至 ${pageKey} 参数=${JSON.stringify(params)}`),
  onCloseModal: () => flashRuntimeToast('[预览动作] 关闭当前弹窗'),
  onNotify: (_type, msg) => flashRuntimeToast(msg),
  onConfirm: async (msg) => window.confirm(msg),
});

const onRuntimeFieldInput = (fieldKey: string, rawVal: any, trigger: 'onChange' | 'onBlur' | 'onEnter') => {
  if (!interactiveMode.value) return;
  const field = getFieldObj(fieldKey);
  const val = (field?.uiComponent === 'number' || field?.type === 'decimal') && rawVal !== '' ? Number(rawVal) : rawVal;
  runtimeForm[fieldKey] = val;
  const ctx = buildRuntimeCtx();
  runFieldEvents(field?.events, trigger, val, ctx);
  runComputedFields(props.fields, ctx, fieldKey);
};

const handlePreviewButton = (btn: ActionButtonItem) => {
  if (!interactiveMode.value) return;
  const cfg = btn.actionConfig || {
    actionType: btn.targetApi ? 'apiRequest' : 'hook',
    apiUrl: btn.targetApi,
    confirmText: btn.confirmRequired ? `确认执行「${btn.label}」？` : undefined,
    onClickHook: `on${btn.id.replace(/[^a-zA-Z0-9]/g, '')}`,
  };
  void runButtonAction(cfg, buildRuntimeCtx());
};

const containerRef = ref<HTMLElement | null>(null);
const gridStyle = computed(() => {
  const maxY = props.blocks.reduce((m, b) => Math.max(m, b.grid.y + b.grid.h), 0);
  return { position: 'relative' as const, minHeight: `${Math.max(520, maxY * props.rowHeight + 24)}px`, background: '#f8fafc', border: '1px dashed #cbd5e1', borderRadius: '8px' };
});
const getFieldObj = (key: string) => props.fields.find((f) => f.key === key);
const getFieldLabel = (key: string) => getFieldObj(key)?.label || key;
const isFieldRequired = (key: string) => Boolean(props.fields.find((f) => f.key === key)?.required);
const getActiveTabBlocks = (blk: PdeBlock): PdeBlock[] => {
  const tabs = blk.props?.tabs || [];
  const activeId = blk.props?.activeTabId || tabs[0]?.id;
  return tabs.find((t: any) => t.id === activeId)?.blocks || [];
};

// 006a1: 行内编辑子表 —— 交互模式下按块暂存明细行，静态预览回落 Mock 前 3 行
const estRowsMap = reactive<Record<string, Record<string, any>[]>>({});
const getEstRows = (blk: PdeBlock): Record<string, any>[] => estRowsMap[blk.id] ?? props.mockRows.slice(0, 3);
const setEstRows = (blk: PdeBlock, rows: Record<string, any>[]) => { estRowsMap[blk.id] = rows; };
const onEstCellChange = (payload: { rowIndex: number; fieldKey: string; value: any }) => {
  flashRuntimeToast(`[子表联动] 第 ${payload.rowIndex + 1} 行 ${getFieldLabel(payload.fieldKey)} 已改为 ${String(payload.value)}`);
};
const getBlockStyle = (b: PdeBlock) => ({ position: 'absolute' as const, left: `${(b.grid.x / 12) * 100}%`, top: `${b.grid.y * props.rowHeight}px`, width: `calc(${(b.grid.w / 12) * 100}% - 10px)`, height: `${b.grid.h * props.rowHeight - 10}px`, margin: '5px' });

const startResize = (e: MouseEvent, blk: PdeBlock) => {
  if (!containerRef.value) return;
  const startX = e.clientX, startY = e.clientY, origW = blk.grid.w, origH = blk.grid.h, colW = containerRef.value.clientWidth / 12;
  const onMove = (ev: MouseEvent) => emit('update-size', blk.id, {
    w: Math.max(1, Math.min(12 - blk.grid.x, origW + Math.round((ev.clientX - startX) / colW))),
    h: Math.max(1, Math.min(20, origH + Math.round((ev.clientY - startY) / props.rowHeight))),
  });
  const onUp = () => { window.removeEventListener('mousemove', onMove); window.removeEventListener('mouseup', onUp); };
  window.addEventListener('mousemove', onMove);
  window.addEventListener('mouseup', onUp);
};
const startDrag = (e: MouseEvent, blk: PdeBlock) => {
  if (!containerRef.value) return;
  const startX = e.clientX, startY = e.clientY, origX = blk.grid.x, origY = blk.grid.y, colW = containerRef.value.clientWidth / 12;
  const onMove = (ev: MouseEvent) => emit('update-grid', blk.id, { x: Math.max(0, Math.min(12 - blk.grid.w, origX + Math.round((ev.clientX - startX) / colW))), y: Math.max(0, origY + Math.round((ev.clientY - startY) / props.rowHeight)) });
  const onUp = () => { window.removeEventListener('mousemove', onMove); window.removeEventListener('mouseup', onUp); };
  window.addEventListener('mousemove', onMove);
  window.addEventListener('mouseup', onUp);
};
</script>

<style scoped>
.canvas-wrap { display: flex; flex-direction: column; gap: 8px; }
.runtime-bar { display: flex; justify-content: space-between; align-items: center; padding: 6px 10px; background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 6px; font-size: 12px; color: #1e40af; }
.rt-toggle { display: flex; align-items: center; gap: 6px; cursor: pointer; font-weight: 600; }
.rt-toast { background: #1e293b; color: #fff; padding: 2px 10px; border-radius: 999px; font-size: 11px; }
.grid-block { background: #fff; border: 1px solid #e2e8f0; border-radius: 6px; cursor: move; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,.06); display: flex; flex-direction: column; }
.grid-block.selected { border: 2px solid #2563eb; }
.grid-block.ai-changed { border: 2px solid #f59e0b; background: #fffbeb; box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.16); }
.ai-badge { font-style: normal; margin-left: 6px; padding: 1px 6px; border-radius: 999px; background: #fef3c7; color: #b45309; border: 1px solid #fcd34d; font-size: 10px; }
.ai-field-hl { background: #fef3c7 !important; color: #92400e; }
.clickable-field { cursor: pointer; }
.clickable-field:hover { outline: 1px dashed #2563eb; outline-offset: -1px; }
.block-header { display: flex; justify-content: space-between; padding: 6px 10px; background: #f1f5f9; font-size: 12px; font-weight: 600; }
.hdr-ops { display: flex; align-items: center; gap: 6px; }
.cite-btn { border: 1px solid #cbd5e1; background: #fff; color: #2563eb; border-radius: 4px; padding: 1px 6px; font-size: 11px; cursor: pointer; }
.cite-btn:hover { background: #eff6ff; }
.del-btn { border: none; background: transparent; color: #ef4444; cursor: pointer; }
.block-body { padding: 10px; font-size: 12px; flex: 1; min-height: 0; overflow: auto; }
.btn-bar-preview { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.demo-btn { padding: 5px 12px; border-radius: 4px; font-size: 12px; border: 1px solid #cbd5e1; background: #fff; color: #1e293b; }
.demo-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.demo-btn.danger { background: #dc2626; color: #fff; border-color: #dc2626; }
.demo-btn.ghost { background: #f8fafc; color: #475569; border-style: dashed; }
.mock-filter { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.filter-item { display: flex; align-items: center; gap: 6px; }
.filter-lbl { font-size: 12px; color: #475569; white-space: nowrap; }
.filter-inp { width: 130px; padding: 4px 8px; border: 1px solid #cbd5e1; border-radius: 4px; background: #f8fafc; font-size: 12px; }
.filter-actions { display: flex; gap: 6px; }
.filter-btn { padding: 4px 10px; border-radius: 4px; font-size: 12px; border: 1px solid #cbd5e1; background: #fff; color: #1e293b; }
.filter-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.btn-tag { display: inline-block; padding: 2px 8px; margin-right: 6px; background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 4px; }
.mock-table { width: 100%; border-collapse: collapse; }
.mock-table th, .mock-table td { border: 1px solid #e2e8f0; padding: 4px 8px; text-align: left; white-space: nowrap; }
.act-cell { white-space: nowrap; }
.tbl-btn { display: inline-block; margin-left: 4px; padding: 1px 6px; border-radius: 3px; font-size: 11px; border: 1px solid #cbd5e1; background: #fff; color: #1e293b; }
.tbl-btn:first-child { margin-left: 0; }
.tbl-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.tbl-btn.danger { background: #dc2626; color: #fff; border-color: #dc2626; }
.tbl-btn.ghost { background: #f8fafc; color: #475569; border-style: dashed; }
.form-grid { display: grid; gap: 10px; }
.form-cell { display: flex; flex-direction: column; gap: 4px; }
.form-cell.full-span { grid-column: 1 / -1; }
.form-cell input, .mock-select, .mock-ta { padding: 5px 8px; border: 1px solid #cbd5e1; border-radius: 4px; background: #f8fafc; font-size: 12px; width: 100%; }
.mock-custom { padding: 5px 8px; border: 1px dashed #f59e0b; border-radius: 4px; background: #fffbeb; color: #b45309; font-size: 11px; }
.mock-switch { display: flex; gap: 12px; padding: 4px 2px; font-size: 12px; color: #334155; }
.mock-upload { display: inline-block; padding: 4px 10px; border: 1px dashed #94a3b8; border-radius: 4px; background: #f8fafc; color: #475569; font-size: 11px; }
.mock-date { display: flex; justify-content: space-between; padding: 5px 8px; border: 1px solid #cbd5e1; border-radius: 4px; background: #f8fafc; color: #64748b; font-size: 12px; }
.tab-group-box { display: flex; flex-direction: column; gap: 8px; }
.tg-tabs { display: flex; gap: 4px; border-bottom: 1px solid #cbd5e1; padding-bottom: 6px; flex-wrap: wrap; }
.tg-tab { border: 1px solid #cbd5e1; background: #f8fafc; color: #475569; padding: 4px 10px; border-radius: 5px; cursor: pointer; font-size: 12px; }
.tg-tab.active { background: #2563eb; color: #fff; border-color: #2563eb; font-weight: 600; }
.tg-body { display: flex; flex-direction: column; gap: 8px; }
.tg-sub-blk { border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px; background: #fff; cursor: pointer; transition: border-color .15s, box-shadow .15s; }
.tg-sub-blk:hover { border-color: #93c5fd; }
.tg-sub-blk.selected { border: 2px solid #2563eb; box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.14); }
.tg-sub-blk.ai-changed { border: 2px solid #f59e0b; background: #fffbeb; }
.tg-sub-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; padding-bottom: 4px; border-bottom: 1px dashed #e2e8f0; }
.tg-sub-title { font-size: 11px; font-weight: 600; color: #475569; }
.clickable-btn { cursor: pointer; }
.clickable-btn:hover { outline: 1px dashed #2563eb; outline-offset: 1px; }
.resize-handle { position: absolute; right: 2px; bottom: 2px; width: 12px; height: 12px; cursor: nwse-resize; background: linear-gradient(135deg, transparent 50%, #94a3b8 50%); border-radius: 0 0 4px 0; }
.req { color: #ef4444; }
.form-footer { margin-top: 12px; text-align: right; }
.submit-mock { display: inline-block; padding: 5px 14px; background: #2563eb; color: #fff; border-radius: 4px; font-size: 12px; }
.step-row { display: flex; gap: 8px; }
.step-pill { flex: 1; text-align: center; padding: 6px; background: #f1f5f9; border-radius: 4px; color: #64748b; }
.step-pill.active { background: #dbeafe; color: #1d4ed8; font-weight: 600; }
.kpi-row { display: flex; gap: 10px; }
.kpi-pill { flex: 1; background: #f8fafc; border: 1px solid #e2e8f0; padding: 6px; border-radius: 4px; display: flex; flex-direction: column; align-items: center; }
.warn { color: #d97706; margin-top: 6px; font-weight: 500; }
</style>
