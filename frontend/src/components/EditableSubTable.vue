<template>
  <div class="est-wrap">
    <div v-if="title" class="est-title">{{ title }}</div>
    <div v-if="!readonly && allowAdd !== false" class="est-toolbar">
      <button type="button" class="est-add-btn" @click="addRow">+ 新增明细行</button>
    </div>
    <table class="est-table">
      <thead>
        <tr>
          <th v-for="c in columns" :key="c">{{ fieldLabel(c) }}</th>
          <th v-if="showDeleteCol" class="est-op-col">操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(row, idx) in rows" :key="idx">
          <td v-for="c in columns" :key="c">
            <select
              v-if="fieldComp(c) === 'select'"
              :value="row[c] ?? ''"
              :disabled="readonly"
              @change="onCellChange(idx, c, ($event.target as HTMLSelectElement).value)"
            >
              <option value="">请选择{{ fieldLabel(c) }}</option>
              <option v-for="opt in cellOptions(c)" :key="String(opt.value)" :value="opt.value">{{ opt.label }}</option>
            </select>
            <input
              v-else-if="fieldComp(c) === 'number'"
              type="number"
              step="any"
              :value="row[c] ?? ''"
              :disabled="readonly"
              @input="onCellInput(idx, c, ($event.target as HTMLInputElement).value)"
            />
            <input
              v-else-if="fieldComp(c) === 'date'"
              type="date"
              :value="row[c] ?? ''"
              :disabled="readonly"
              @change="onCellChange(idx, c, ($event.target as HTMLInputElement).value)"
            />
            <input
              v-else
              :value="row[c] ?? ''"
              :disabled="readonly"
              :placeholder="`请输入${fieldLabel(c)}`"
              @input="onCellInput(idx, c, ($event.target as HTMLInputElement).value)"
            />
          </td>
          <td v-if="showDeleteCol" class="est-op-col">
            <button type="button" class="est-del-btn" @click="removeRow(idx)">删除</button>
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td :colspan="columns.length + (showDeleteCol ? 1 : 0)" class="est-empty">暂无明细行，点击「+ 新增明细行」开始录入</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { EntityField, FieldOptionItem } from '../types/pde';
import type { ProjectDictItem } from '../api/pdeDictClient';

// 006a1: 主子表行内编辑区块 —— 画布静态预览与演示态行内增删改共用
const props = defineProps<{
  title?: string;
  columns: string[];
  fields: EntityField[];
  modelValue: Record<string, any>[];
  readonly?: boolean;
  allowAdd?: boolean;
  allowDelete?: boolean;
  projectDicts?: ProjectDictItem[];
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', rows: Record<string, any>[]): void;
  (e: 'cell-change', payload: { rowIndex: number; fieldKey: string; value: any }): void;
}>();

const rows = computed(() => props.modelValue || []);
const showDeleteCol = computed(() => !props.readonly && props.allowDelete !== false);

const fieldOf = (key: string): EntityField | undefined => props.fields.find((f) => f.key === key);
const fieldLabel = (key: string) => fieldOf(key)?.label || key;
const fieldComp = (key: string) => fieldOf(key)?.uiComponent || 'input';

// select 控件选项：绑定 dictCode 时读取项目字典，未绑定回退字段静态 options
const cellOptions = (key: string): FieldOptionItem[] => {
  const f = fieldOf(key);
  if (f?.dictCode) {
    const dict = (props.projectDicts || []).find((d) => d.dict_code === f.dictCode);
    if (dict?.options?.length) return dict.options.map((o) => ({ label: o.label, value: o.value }));
  }
  return f?.uiProps?.options || [];
};

const onCellChange = (rowIndex: number, fieldKey: string, value: any) => {
  emit('update:modelValue', rows.value.map((r, i) => (i === rowIndex ? { ...r, [fieldKey]: value } : r)));
  emit('cell-change', { rowIndex, fieldKey, value });
};

const onCellInput = (rowIndex: number, fieldKey: string, rawVal: string) => {
  const value = fieldComp(fieldKey) === 'number' && rawVal !== '' ? Number(rawVal) : rawVal;
  onCellChange(rowIndex, fieldKey, value);
};

const addRow = () => {
  const blank: Record<string, any> = {};
  for (const c of props.columns) blank[c] = fieldComp(c) === 'number' ? 0 : '';
  emit('update:modelValue', [...rows.value, blank]);
};

const removeRow = (rowIndex: number) => {
  emit('update:modelValue', rows.value.filter((_, i) => i !== rowIndex));
};
</script>

<style scoped>
.est-wrap { display: flex; flex-direction: column; gap: 8px; font-size: 12px; }
.est-title { font-weight: 600; color: #334155; }
.est-add-btn { align-self: flex-start; padding: 4px 10px; border: 1px solid #2563eb; background: #eff6ff; color: #1d4ed8; border-radius: 4px; cursor: pointer; font-size: 12px; }
.est-add-btn:hover { background: #dbeafe; }
.est-table { width: 100%; border-collapse: collapse; }
.est-table th, .est-table td { border: 1px solid #e2e8f0; padding: 4px 8px; text-align: left; }
.est-table th { background: #f8fafc; color: #334155; white-space: nowrap; }
.est-table input, .est-table select { width: 100%; min-width: 90px; padding: 4px 8px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 12px; box-sizing: border-box; }
.est-table input:disabled, .est-table select:disabled { background: #f1f5f9; color: #94a3b8; }
.est-op-col { width: 56px; white-space: nowrap; }
.est-del-btn { padding: 2px 8px; border: 1px solid #fecaca; background: #fef2f2; color: #dc2626; border-radius: 4px; cursor: pointer; font-size: 11px; }
.est-del-btn:hover { background: #fee2e2; }
.est-empty { text-align: center; color: #94a3b8; padding: 14px !important; }
</style>
