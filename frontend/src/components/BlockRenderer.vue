<template>
  <div v-if="blk.type === 'ButtonBar'" class="btn-bar-preview">
    <button
      v-for="btn in blk.props.buttons || []"
      :key="btn.id"
      type="button"
      class="demo-btn"
      :class="[btn.variant, { 'is-interactive': previewMode }]"
      @mousedown.stop
      @click.stop="previewMode ? $emit('button-click', btn) : $emit('select-block', blk.id)"
    >
      {{ btn.label }} <small v-if="btn.confirmRequired">(确认)</small>
    </button>
  </div>

  <div v-else-if="blk.type === 'FilterBar'" class="mock-filter">
    <div
      v-for="f in blk.props.fields || blk.props.filterFields || []"
      :key="f"
      class="filter-item"
      :class="{ 'clickable-field': !previewMode }"
      @click.stop="!previewMode && $emit('select-field', f, blk.id)"
    >
      <span class="filter-lbl">{{ getFieldLabel(f) }}</span>
      <input
        v-if="previewMode"
        v-model="filterDraft[f]"
        class="filter-inp is-editable"
        :placeholder="`请输入${getFieldLabel(f)}`"
        @mousedown.stop
        @keyup.enter="$emit('apply-filter')"
      />
      <input v-else class="filter-inp" :placeholder="`请输入${getFieldLabel(f)}`" readonly />
    </div>
    <div class="filter-actions">
      <button
        v-for="(a, idx) in blk.props.actions || ['查询', '重置']"
        :key="a"
        type="button"
        class="filter-btn"
        :class="{ primary: idx === 0, 'is-interactive': previewMode }"
        @mousedown.stop
        @click.stop="
          previewMode
            ? idx === 0 || String(a).includes('查')
              ? $emit('apply-filter')
              : $emit('reset-filter')
            : $emit('select-block', blk.id)
        "
      >
        {{ a }}
      </button>
    </div>
  </div>

  <div v-else-if="blk.type === 'DataTable'" class="table-wrap">
    <table class="mock-table">
      <thead>
        <tr>
          <th
            v-for="c in blk.props.columns"
            :key="c"
            :class="{ 'clickable-field': !previewMode, 'ai-field-hl': !previewMode && highlightFieldKeys?.includes(c) }"
            @click.stop="!previewMode && $emit('select-field', c, blk.id)"
          >
            {{ getFieldLabel(c) }}
          </th>
          <th v-if="(blk.props.rowActions || []).length">操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-if="previewMode && !displayRows.length">
          <td :colspan="(blk.props.columns?.length || 1) + ((blk.props.rowActions || []).length ? 1 : 0)" class="empty-row">
            暂无匹配数据，请调整筛选条件或点击「重置」
          </td>
        </tr>
        <tr
          v-for="(row, idx) in displayRows"
          :key="idx"
          :class="{ 'row-selected': previewMode && selectedRow === row }"
          @click.stop="previewMode && $emit('select-row', row, idx)"
        >
          <td v-for="c in blk.props.columns" :key="c">
            <span>{{ row[c] ?? '-' }}</span>
            <button
              v-for="cb in blk.props.columnButtons?.[c] || []"
              :key="cb.id"
              type="button"
              class="tbl-btn"
              :class="[cb.variant || 'default', { 'is-interactive': previewMode }]"
              @mousedown.stop
              @click.stop="previewMode ? $emit('button-click', cb, row, idx) : $emit('select-block', blk.id)"
            >
              {{ cb.label }}
            </button>
          </td>
          <td v-if="(blk.props.rowActions || []).length" class="act-cell">
            <button
              v-for="act in blk.props.rowActions"
              :key="act.id"
              type="button"
              class="tbl-btn"
              :class="[act.variant || 'default', { 'is-interactive': previewMode }]"
              @mousedown.stop
              @click.stop="previewMode ? $emit('button-click', act, row, idx) : $emit('select-block', blk.id)"
            >
              {{ act.label }}
            </button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>

  <div v-else-if="blk.type === 'FormSection'" class="form-preview">
    <div class="form-grid" :style="{ gridTemplateColumns: `repeat(${blk.props.columns || 2}, 1fr)` }">
      <div
        v-for="fk in blk.props.formFields"
        :key="fk"
        class="form-cell"
        :class="{
          'clickable-field': !previewMode,
          'full-span': getFieldObj(fk)?.uiComponent === 'textarea',
        }"
        @click.stop="!previewMode && $emit('select-field', fk, blk.id)"
      >
        <label>
          {{ getFieldLabel(fk) }}
          <span v-if="isFieldRequired(fk)" class="req">*</span>
          <em v-if="getFieldObj(fk)?.sourceType === 'computed'" class="comp-tag">自动计算</em>
        </label>

        <template v-if="previewMode">
          <div v-if="getFieldObj(fk)?.uiComponent === 'custom'" class="mock-custom">
            ⚙ 自定义: {{ getFieldObj(fk)?.customNote || '自定义组件' }}
          </div>
          <select
            v-else-if="getFieldObj(fk)?.uiComponent === 'select'"
            v-model="formState[fk]"
            class="mock-select is-editable"
            @mousedown.stop
          >
            <option value="">请选择{{ getFieldLabel(fk) }}</option>
            <option value="选项A">选项A</option>
            <option value="选项B">选项B</option>
            <option value="已确认">已确认</option>
            <option value="待审批">待审批</option>
          </select>
          <textarea
            v-else-if="getFieldObj(fk)?.uiComponent === 'textarea'"
            v-model="formState[fk]"
            rows="2"
            :placeholder="`请输入${getFieldLabel(fk)}`"
            class="mock-ta is-editable"
            @mousedown.stop
          ></textarea>
          <div v-else-if="getFieldObj(fk)?.uiComponent === 'switch'" class="mock-switch" @mousedown.stop>
            <label class="sw-opt">
              <input type="radio" :name="`sw_${blk.id}_${fk}`" :value="true" v-model="formState[fk]" /> 是
            </label>
            <label class="sw-opt">
              <input type="radio" :name="`sw_${blk.id}_${fk}`" :value="false" v-model="formState[fk]" /> 否
            </label>
          </div>
          <input
            v-else-if="getFieldObj(fk)?.uiComponent === 'date'"
            v-model="formState[fk]"
            type="date"
            class="is-editable"
            @mousedown.stop
          />
          <input
            v-else-if="getFieldObj(fk)?.uiComponent === 'number' || getFieldObj(fk)?.sourceType === 'computed'"
            v-model="formState[fk]"
            type="number"
            :readonly="getFieldObj(fk)?.sourceType === 'computed'"
            :class="{ 'is-readonly': getFieldObj(fk)?.sourceType === 'computed', 'is-editable': getFieldObj(fk)?.sourceType !== 'computed' }"
            :placeholder="getFieldObj(fk)?.sourceType === 'computed' ? '公式自动计算' : '请输入数字'"
            @mousedown.stop
          />
          <input
            v-else
            v-model="formState[fk]"
            class="is-editable"
            :placeholder="`请输入${getFieldLabel(fk)}`"
            @mousedown.stop
          />
          <span v-if="formErrors[fk]" class="field-err">{{ formErrors[fk] }}</span>
        </template>

        <template v-else>
          <div v-if="getFieldObj(fk)?.uiComponent === 'custom'" class="mock-custom">
            ⚙ 自定义: {{ getFieldObj(fk)?.customNote || '自定义组件' }}
          </div>
          <select v-else-if="getFieldObj(fk)?.uiComponent === 'select'" disabled class="mock-select">
            <option>请选择{{ getFieldLabel(fk) }}</option>
          </select>
          <textarea
            v-else-if="getFieldObj(fk)?.uiComponent === 'textarea'"
            rows="2"
            :placeholder="`请输入${getFieldLabel(fk)}`"
            readonly
            class="mock-ta"
          ></textarea>
          <div v-else-if="getFieldObj(fk)?.uiComponent === 'switch'" class="mock-switch">
            <span>◉ 是</span><span>○ 否</span>
          </div>
          <div v-else-if="getFieldObj(fk)?.uiComponent === 'upload'" class="mock-upload">
            📎 点击上传附件
          </div>
          <div v-else-if="getFieldObj(fk)?.uiComponent === 'date'" class="mock-date">
            <span>YYYY-MM-DD</span><span>📅</span>
          </div>
          <input
            v-else
            :value="mockRows[0]?.[fk] ?? ''"
            :placeholder="getFieldObj(fk)?.uiComponent === 'number' ? '请输入数字' : `请输入${getFieldLabel(fk)}`"
            readonly
          />
        </template>
      </div>
    </div>
    <div class="form-footer">
      <button
        type="button"
        class="submit-mock"
        :class="{ 'is-interactive': previewMode }"
        @mousedown.stop
        @click.stop="previewMode ? $emit('form-submit', blk) : $emit('select-block', blk.id)"
      >
        {{ blk.props.submitText || '提交保存' }}
      </button>
    </div>
  </div>

  <div v-else-if="blk.type === 'StepFlow'" class="step-row">
    <button
      v-for="(st, i) in blk.props.steps"
      :key="i"
      type="button"
      class="step-pill"
      :class="{ active: i === activeStepIndex, 'is-interactive': previewMode }"
      @mousedown.stop
      @click.stop="previewMode ? $emit('step-click', blk, i) : $emit('select-block', blk.id)"
    >
      {{ st }}
    </button>
  </div>

  <div v-else-if="blk.type === 'StatCards'" class="kpi-row">
    <div v-for="it in blk.props.items" :key="it.label" class="kpi-pill">
      <strong>{{ it.value }}</strong>
      <span>{{ it.label }}</span>
    </div>
  </div>

  <div v-else class="mock-detail">
    <p
      v-for="f in blk.props.displayFields"
      :key="f"
      :class="{ 'clickable-field': !previewMode, 'ai-field-hl': !previewMode && highlightFieldKeys?.includes(f) }"
      @click.stop="!previewMode && $emit('select-field', f, blk.id)"
    >
      <strong>{{ getFieldLabel(f) }}:</strong> {{ detailSourceRow?.[f] ?? '-' }}
    </p>
    <p v-if="blk.props.alertRule" class="warn">红线规则: {{ blk.props.alertRule }}</p>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { ActionButtonItem, EntityField, PdeBlock } from '../types/pde';

const props = defineProps<{
  blk: PdeBlock;
  fields: EntityField[];
  mockRows: Record<string, any>[];
  previewMode?: boolean;
  filterDraft: Record<string, string>;
  formState: Record<string, any>;
  formErrors: Record<string, string>;
  selectedRow?: Record<string, any> | null;
  stepOverride?: number;
  highlightFieldKeys?: string[];
  compactRows?: boolean;
}>();

defineEmits<{
  (e: 'select-field', fieldKey: string, blockId: string): void;
  (e: 'select-block', blockId: string): void;
  (e: 'apply-filter'): void;
  (e: 'reset-filter'): void;
  (e: 'button-click', btn: ActionButtonItem, row?: Record<string, any>, rowIndex?: number): void;
  (e: 'form-submit', blk: PdeBlock): void;
  (e: 'step-click', blk: PdeBlock, index: number): void;
  (e: 'select-row', row: Record<string, any>, rowIndex: number): void;
}>();

const getFieldObj = (key: string) => props.fields.find((f) => f.key === key);
const getFieldLabel = (key: string) => getFieldObj(key)?.label || key;
const isFieldRequired = (key: string) => Boolean(getFieldObj(key)?.required);

const displayRows = computed(() =>
  props.compactRows && !props.previewMode ? props.mockRows.slice(0, 3) : props.mockRows,
);
const detailSourceRow = computed(() => props.selectedRow || props.mockRows[0] || {});
const activeStepIndex = computed(() =>
  typeof props.stepOverride === 'number' ? props.stepOverride : (props.blk.props.currentStep ?? 0),
);
</script>

<style scoped>
.clickable-field { cursor: pointer; }
.clickable-field:hover { outline: 1px dashed #2563eb; outline-offset: -1px; }
.ai-field-hl { background: #fef3c7 !important; color: #92400e; }
.btn-bar-preview { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.demo-btn { padding: 5px 12px; border-radius: 4px; font-size: 12px; border: 1px solid #cbd5e1; background: #fff; color: #1e293b; }
.demo-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.demo-btn.danger { background: #dc2626; color: #fff; border-color: #dc2626; }
.demo-btn.ghost { background: #f8fafc; color: #475569; border-style: dashed; }
.is-interactive { cursor: pointer; transition: transform .1s, opacity .15s; }
.is-interactive:hover { opacity: 0.9; }
.is-interactive:active { transform: scale(0.98); }
.mock-filter { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.filter-item { display: flex; align-items: center; gap: 6px; }
.filter-lbl { font-size: 12px; color: #475569; white-space: nowrap; }
.filter-inp { width: 130px; padding: 4px 8px; border: 1px solid #cbd5e1; border-radius: 4px; background: #f8fafc; font-size: 12px; }
.filter-actions { display: flex; gap: 6px; }
.filter-btn { padding: 4px 10px; border-radius: 4px; font-size: 12px; border: 1px solid #cbd5e1; background: #fff; color: #1e293b; }
.filter-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.table-wrap { width: 100%; overflow-x: auto; }
.mock-table { width: 100%; border-collapse: collapse; }
.mock-table th, .mock-table td { border: 1px solid #e2e8f0; padding: 5px 8px; text-align: left; white-space: nowrap; }
.mock-table tbody tr.row-selected { background: #eff6ff; }
.empty-row { text-align: center !important; color: #64748b; padding: 16px !important; }
.act-cell { white-space: nowrap; }
.tbl-btn { display: inline-block; margin-left: 4px; padding: 2px 7px; border-radius: 3px; font-size: 11px; border: 1px solid #cbd5e1; background: #fff; color: #1e293b; }
.tbl-btn:first-child { margin-left: 0; }
.tbl-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.tbl-btn.danger { background: #dc2626; color: #fff; border-color: #dc2626; }
.tbl-btn.ghost { background: #f8fafc; color: #475569; border-style: dashed; }
.form-grid { display: grid; gap: 10px; }
.form-cell { display: flex; flex-direction: column; gap: 4px; }
.form-cell.full-span { grid-column: 1 / -1; }
.form-cell input, .mock-select, .mock-ta { padding: 5px 8px; border: 1px solid #cbd5e1; border-radius: 4px; background: #f8fafc; font-size: 12px; width: 100%; }
.is-editable { background: #fff !important; border-color: #94a3b8 !important; }
.is-editable:focus { outline: none; border-color: #2563eb !important; box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.12); }
.is-readonly { background: #f1f5f9 !important; color: #475569; }
.comp-tag { font-style: normal; margin-left: 4px; padding: 0 4px; border-radius: 3px; background: #ecfeff; color: #0e7490; font-size: 10px; border: 1px solid #a5f3fc; }
.field-err { font-size: 11px; color: #dc2626; }
.mock-custom { padding: 5px 8px; border: 1px dashed #f59e0b; border-radius: 4px; background: #fffbeb; color: #b45309; font-size: 11px; }
.mock-switch { display: flex; gap: 12px; padding: 4px 2px; font-size: 12px; color: #334155; }
.sw-opt { display: inline-flex; align-items: center; gap: 4px; cursor: pointer; }
.mock-upload { display: inline-block; padding: 4px 10px; border: 1px dashed #94a3b8; border-radius: 4px; background: #f8fafc; color: #475569; font-size: 11px; }
.mock-date { display: flex; justify-content: space-between; padding: 5px 8px; border: 1px solid #cbd5e1; border-radius: 4px; background: #f8fafc; color: #64748b; font-size: 12px; }
.req { color: #ef4444; }
.form-footer { margin-top: 12px; text-align: right; }
.submit-mock { display: inline-block; padding: 5px 14px; background: #2563eb; color: #fff; border: none; border-radius: 4px; font-size: 12px; }
.step-row { display: flex; gap: 8px; }
.step-pill { flex: 1; text-align: center; padding: 6px; background: #f1f5f9; border: none; border-radius: 4px; color: #64748b; font-size: 12px; }
.step-pill.active { background: #dbeafe; color: #1d4ed8; font-weight: 600; }
.kpi-row { display: flex; gap: 10px; }
.kpi-pill { flex: 1; background: #f8fafc; border: 1px solid #e2e8f0; padding: 6px; border-radius: 4px; display: flex; flex-direction: column; align-items: center; }
.warn { color: #d97706; margin-top: 6px; font-weight: 500; }
</style>
