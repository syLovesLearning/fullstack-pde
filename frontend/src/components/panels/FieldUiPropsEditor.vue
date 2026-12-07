<template>
  <div v-if="meta" class="ui-props-box">
    <div class="up-title">组件参数 · {{ meta.elTag }}</div>

    <!-- 数字 / 滑块 / 评分范围 -->
    <template v-if="meta.hasNumericRange">
      <div class="up-grid-3">
        <label class="up-cell">
          <span>最小值 min</span>
          <input type="number" :value="propsObj.min ?? 0" @input="patchProp('min', numOrUndef($event))" />
        </label>
        <label class="up-cell">
          <span>最大值 max</span>
          <input type="number" :value="propsObj.max ?? 99999999" @input="patchProp('max', numOrUndef($event))" />
        </label>
        <label class="up-cell">
          <span>步长 step</span>
          <input type="number" step="0.01" :value="propsObj.step ?? 1" @input="patchProp('step', numOrUndef($event))" />
        </label>
      </div>
      <div v-if="field.uiComponent === 'number'" class="up-grid-2">
        <label class="up-cell">
          <span>小数精度 precision</span>
          <input type="number" min="0" max="8" :value="propsObj.precision ?? 2" @input="patchProp('precision', numOrUndef($event))" />
        </label>
        <label class="up-cell">
          <span>按钮位置</span>
          <select :value="propsObj.controlsPosition ?? 'right'" @change="patchProp('controlsPosition', ($event.target as HTMLSelectElement).value)">
            <option value="right">右侧上下 (right)</option>
            <option value="">两侧加减 (-/+)</option>
          </select>
        </label>
      </div>
    </template>

    <!-- 日期 / 时间 / 范围选择器参数 -->
    <template v-else-if="meta.hasDateRange || field.uiComponent === 'date' || field.uiComponent === 'datetime' || field.uiComponent === 'time'">
      <div class="up-grid-2">
        <label class="up-cell">
          <span>值格式 value-format</span>
          <input :value="propsObj.valueFormat || meta.defaultProps?.valueFormat || ''" @input="patchProp('valueFormat', ($event.target as HTMLInputElement).value)" />
        </label>
        <label v-if="meta.hasDateRange" class="up-cell">
          <span>分隔符</span>
          <input :value="propsObj.rangeSeparator || '至'" @input="patchProp('rangeSeparator', ($event.target as HTMLInputElement).value)" />
        </label>
      </div>
      <div v-if="meta.hasDateRange" class="up-grid-2">
        <label class="up-cell">
          <span>开始占位符</span>
          <input :value="propsObj.startPlaceholder || '开始时间'" @input="patchProp('startPlaceholder', ($event.target as HTMLInputElement).value)" />
        </label>
        <label class="up-cell">
          <span>结束占位符</span>
          <input :value="propsObj.endPlaceholder || '结束时间'" @input="patchProp('endPlaceholder', ($event.target as HTMLInputElement).value)" />
        </label>
      </div>
    </template>

    <!-- 下拉 / 单选 / 多选 / 级联选项列表 -->
    <template v-else-if="meta.hasOptions">
      <label class="up-cell">
        <span>绑定项目字典 (dictCode)</span>
        <select :value="field.dictCode || ''" @change="onDictCodeChange(($event.target as HTMLSelectElement).value)">
          <option value="">手动维护静态选项</option>
          <option v-for="d in projectDicts" :key="d.dict_code" :value="d.dict_code">{{ d.dict_name }} ({{ d.dict_code }})</option>
        </select>
      </label>
      <div v-if="field.dictCode" class="up-cell">
        <span>字典选项预览（{{ boundDictOptions.length }} 项）</span>
        <div class="dict-preview">
          <span v-for="o in boundDictOptions" :key="String(o.value)" class="dict-tag" :class="o.color">{{ o.label }}</span>
        </div>
      </div>
      <label v-else class="up-cell">
        <span>选项配置（每行 格式：显示名:值，如 审批通过:1）</span>
        <textarea rows="3" :value="optionsText" @change="updateOptionsFromText(($event.target as HTMLTextAreaElement).value)" />
      </label>
    </template>

    <!-- 开关文案 -->
    <template v-else-if="field.uiComponent === 'switch'">
      <div class="up-grid-2">
        <label class="up-cell">
          <span>开启文字</span>
          <input :value="propsObj.activeText || '是'" @input="patchProp('activeText', ($event.target as HTMLInputElement).value)" />
        </label>
        <label class="up-cell">
          <span>关闭文字</span>
          <input :value="propsObj.inactiveText || '否'" @input="patchProp('inactiveText', ($event.target as HTMLInputElement).value)" />
        </label>
      </div>
    </template>

    <!-- 上传限制 -->
    <template v-else-if="field.uiComponent === 'upload'">
      <div class="up-grid-2">
        <label class="up-cell">
          <span>最大文件数 limit</span>
          <input type="number" min="1" :value="propsObj.limit ?? 5" @input="patchProp('limit', numOrUndef($event))" />
        </label>
        <label class="up-cell">
          <span>允许后缀 accept</span>
          <input :value="propsObj.accept || '.pdf,.xlsx,.png,.jpg'" @input="patchProp('accept', ($event.target as HTMLInputElement).value)" />
        </label>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { EntityField, UiComponentProps } from '../../types/pde';
import type { ProjectDictItem } from '../../api/pdeDictClient';
import { getComponentMeta } from '../../data/elementComponentCatalog';

const props = defineProps<{ field: EntityField; projectDicts?: ProjectDictItem[] }>();

const meta = computed(() => getComponentMeta(props.field.uiComponent));
const propsObj = computed<UiComponentProps>(() => props.field.uiProps || {});

const patchProp = (k: keyof UiComponentProps, val: any) => {
  if (!props.field.uiProps) props.field.uiProps = { ...(meta.value?.defaultProps || {}) };
  (props.field.uiProps as any)[k] = val;
};

const numOrUndef = (e: Event) => {
  const v = (e.target as HTMLInputElement).value;
  return v === '' ? undefined : Number(v);
};

const onDictCodeChange = (val: string) => {
  props.field.dictCode = val || undefined;
};
const boundDictOptions = computed(
  () => (props.projectDicts || []).find((d) => d.dict_code === props.field.dictCode)?.options || []
);

const optionsText = computed(() =>
  (propsObj.value.options || meta.value?.defaultProps?.options || [])
    .map((o) => `${o.label}:${o.value}`)
    .join('\n')
);

const updateOptionsFromText = (raw: string) => {
  const list = raw
    .split('\n')
    .map((l) => l.trim())
    .filter(Boolean)
    .map((line) => {
      const idx = line.indexOf(':');
      if (idx === -1) return { label: line, value: line };
      return { label: line.slice(0, idx).trim(), value: line.slice(idx + 1).trim() };
    });
  patchProp('options', list);
};
</script>

<style scoped>
.ui-props-box { background: #f0f9ff; border: 1px solid #bae6fd; border-radius: 6px; padding: 7px 8px; display: flex; flex-direction: column; gap: 6px; }
.up-title { font-size: 11px; font-weight: 700; color: #0369a1; }
.up-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
.up-grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 6px; }
.up-cell { display: flex; flex-direction: column; gap: 2px; font-size: 10px; color: #475569; }
.up-cell input, .up-cell select, .up-cell textarea { font-size: 11px; padding: 3px 6px; border: 1px solid #cbd5e1; border-radius: 4px; background: #fff; font-family: inherit; }
.dict-preview { display: flex; flex-wrap: wrap; gap: 4px; }
.dict-tag { padding: 1px 7px; border-radius: 999px; font-size: 10px; font-weight: 600; white-space: nowrap; }
.dict-tag.blue { background: #dbeafe; color: #1d4ed8; }
.dict-tag.green { background: #dcfce7; color: #166534; }
.dict-tag.amber { background: #fef3c7; color: #92400e; }
.dict-tag.red { background: #fee2e2; color: #991b1b; }
.dict-tag.gray { background: #e2e8f0; color: #475569; }
</style>
