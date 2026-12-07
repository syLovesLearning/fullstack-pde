<template>
  <div class="demo-card">
    <div class="dc-title">{{ blk.title }}</div>
    <div v-if="blk.type === 'TabGroup'" class="rt-tabgroup">
      <div class="rt-tg-bar">
        <button
          v-for="tb in blk.props.tabs || []" :key="tb.id" type="button" class="rt-tg-tab"
          :class="{ active: getActiveTabId(blk) === tb.id }"
          @click="blk.props.activeTabId = tb.id; $emit('tab-changed')"
        >{{ tb.label }}</button>
      </div>
      <div class="rt-tg-body">
        <DemoBlockStage
          v-for="sub in getActiveTabBlocks(blk)" :key="sub.id" :blk="sub"
          :page="page" :page-mode="pageMode" :form-state="formState" :field-states="fieldStates"
          :filter-state="filterState" :displayed-rows="displayedRows" :selected-row-ids="selectedRowIds"
          :is-all-selected="isAllSelected" :project-dicts="projectDicts" :preview-role="previewRole"
          :preview-group="previewGroup" :workflow-status="workflowStatus" :is-modal="isModal"
          @trigger-button="(b, r) => $emit('trigger-button', b, r)" @filter-search="$emit('filter-search')"
          @filter-reset="$emit('filter-reset')" @toggle-all="$emit('toggle-all')" @toggle-row="$emit('toggle-row', $event)"
          @field-trigger="(fk, v, t) => $emit('field-trigger', fk, v, t)" @open-picker="$emit('open-picker', $event)"
          @submit-form="$emit('submit-form', $event)" @sub-update="$emit('sub-update', $event)"
          @sub-cell="$emit('sub-cell', $event)" @tab-changed="$emit('tab-changed')"
        />
        <div v-if="!getActiveTabBlocks(blk).length" class="empty-td">当前 Tab 暂无子区块</div>
      </div>
    </div>
    <div v-else-if="blk.type === 'ButtonBar'" class="dc-btn-bar">
      <button v-for="btn in visibleBtns(blk.props.buttons)" :key="btn.id" type="button" class="rt-btn" :class="btn.variant || 'default'" @click="$emit('trigger-button', btn)">{{ btn.label }}</button>
    </div>
    <div v-else-if="blk.type === 'FilterBar'" class="dc-filter">
      <div v-for="fk in blk.props.fields || blk.props.filterFields || []" :key="fk" class="df-item">
        <label>{{ getFieldLabel(page, fk) }}</label>
        <input v-model="filterState[fk]" :placeholder="`请输入${getFieldLabel(page, fk)}`" @input="$emit('field-trigger', fk, filterState[fk], 'onChange')" @keyup.enter="$emit('filter-search')" />
      </div>
      <div class="df-ops">
        <button type="button" class="rt-btn primary" @click="$emit('filter-search')">查询</button>
        <button type="button" class="rt-btn default" @click="$emit('filter-reset')">重置</button>
      </div>
    </div>
    <div v-else-if="blk.type === 'DataTable'" class="dc-table-wrap">
      <table class="rt-table">
        <thead>
          <tr>
            <th style="width: 34px; text-align: center;"><input type="checkbox" :checked="isAllSelected" @change="$emit('toggle-all')" /></th>
            <th v-if="visibleBtns(blk.props.rowActions).length">操作</th>
            <th v-for="col in visibleCols(blk.props.columns)" :key="col">{{ getFieldLabel(page, col) }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, rIdx) in displayedRows" :key="row.id || rIdx" :class="{ selected: selectedRowIds.includes(row.id ?? rIdx) }">
            <td style="text-align: center;"><input type="checkbox" :checked="selectedRowIds.includes(row.id ?? rIdx)" @change="$emit('toggle-row', row.id ?? rIdx)" /></td>
            <td v-if="(blk.props.rowActions || []).length" class="act-td">
              <button v-for="act in visibleBtns(blk.props.rowActions)" :key="act.id" type="button" class="mini-rt-btn" :class="act.variant || 'default'" @click="$emit('trigger-button', act, row)">{{ act.label }}</button>
            </td>
            <td v-for="col in visibleCols(blk.props.columns)" :key="col">
              <template v-for="tag in [resolveDictTag(page, col, row[col], projectDicts)]" :key="col + '_t'">
                <span v-if="tag" class="dict-tag" :class="tag.color">{{ tag.label }}</span>
                <span v-else>{{ row[col] ?? '-' }}</span>
              </template>
              <button v-for="cb in blk.props.columnButtons?.[col] || []" :key="cb.id" type="button" class="mini-rt-btn" :class="cb.variant || 'default'" @click="$emit('trigger-button', cb, row)">{{ cb.label }}</button>
            </td>
          </tr>
          <tr v-if="!displayedRows.length"><td :colspan="visibleCols(blk.props.columns).length + 2" class="empty-td">暂无匹配数据，可点击右上角「重新生成 5 条 Mock」</td></tr>
        </tbody>
      </table>
    </div>
    <div v-else-if="blk.type === 'FormSection'" class="dc-form">
      <div class="rt-form-grid" :style="{ gridTemplateColumns: `repeat(${blk.props.columns || 2}, 1fr)` }">
        <template v-for="fk in blk.props.formFields || []" :key="fk">
          <div v-if="fieldStates[fk]?.visible !== false && canReadField(getFieldObj(page, fk), previewRole, previewGroup)" class="rt-form-cell" :class="{ 'full-span': getFieldObj(page, fk)?.uiComponent === 'textarea' }">
            <label>
              {{ getFieldLabel(page, fk) }}
              <span v-if="fieldStates[fk]?.required ?? getFieldObj(page, fk)?.required" class="req">*</span>
              <span v-if="getFieldObj(page, fk)?.sourceType === 'computed'" class="calc-tag">自动计算</span>
              <span v-else-if="getFieldObj(page, fk)?.sourceType === 'external_api'" class="api-tag">接口回填</span>
            </label>
            <select v-if="getFieldObj(page, fk)?.uiComponent === 'select'" v-model="formState[fk]" :disabled="ro(fk)" @change="$emit('field-trigger', fk, formState[fk], 'onChange')">
              <option value="">请选择{{ getFieldLabel(page, fk) }}</option>
              <option v-for="opt in resolveFieldDictOptions(page, fk, projectDicts)" :key="String(opt.value)" :value="opt.value">{{ opt.label }}</option>
            </select>
            <div v-else-if="getFieldObj(page, fk)?.uiComponent === 'relation_picker'" class="rp-cell">
              <input :value="formState[fk]" readonly placeholder="请选择..." :disabled="ro(fk)" />
              <button type="button" class="rp-pick-btn" :disabled="ro(fk)" @click="$emit('open-picker', fk)">🔍 选择</button>
            </div>
            <textarea v-else-if="getFieldObj(page, fk)?.uiComponent === 'textarea'" v-model="formState[fk]" rows="2" :disabled="ro(fk)" :placeholder="`请输入${getFieldLabel(page, fk)}`" @input="$emit('field-trigger', fk, formState[fk], 'onChange')" @blur="$emit('field-trigger', fk, formState[fk], 'onBlur')"></textarea>
            <input v-else-if="getFieldObj(page, fk)?.uiComponent === 'number' || getFieldObj(page, fk)?.type === 'decimal'" v-model.number="formState[fk]" type="number" step="any" :disabled="ro(fk)" :placeholder="`请输入${getFieldLabel(page, fk)}`" @input="$emit('field-trigger', fk, formState[fk], 'onChange')" @blur="$emit('field-trigger', fk, formState[fk], 'onBlur')" />
            <input v-else-if="getFieldObj(page, fk)?.uiComponent === 'date'" v-model="formState[fk]" type="date" :disabled="ro(fk)" @change="$emit('field-trigger', fk, formState[fk], 'onChange')" />
            <input v-else v-model="formState[fk]" :disabled="ro(fk)" :placeholder="`请输入${getFieldLabel(page, fk)}`" @input="$emit('field-trigger', fk, formState[fk], 'onChange')" @blur="$emit('field-trigger', fk, formState[fk], 'onBlur')" @keyup.enter="$emit('field-trigger', fk, formState[fk], 'onEnter')" />
          </div>
        </template>
      </div>
      <div v-if="pageMode !== 'view'" class="rt-form-footer">
        <button type="button" class="rt-btn primary" @click="$emit('submit-form', blk)">{{ submitLabel(blk) }}</button>
      </div>
    </div>
    <div v-else-if="blk.type === 'StatCards'" class="rt-kpi-row">
      <div v-for="it in blk.props.items || []" :key="it.label" class="rt-kpi"><strong>{{ it.value }}</strong><span>{{ it.label }}</span></div>
    </div>
    <div v-else-if="blk.type === 'StepFlow'" class="rt-steps">
      <span v-for="(st, idx) in blk.props.steps || []" :key="idx" class="rt-step" :class="{ active: idx === (blk.props.currentStep ?? 0) }">{{ idx + 1 }}. {{ st }}</span>
    </div>
    <div v-else-if="blk.type === 'EditableSubTable'" class="dc-form">
      <EditableSubTable :title="blk.title" :columns="blk.props.columns || []" :fields="page.domainModel.entities[0]?.fields || []" v-model="formState[blk.props?.subFieldKey || 'items']" :readonly="pageMode === 'view'" :allow-add="blk.props.allowAdd" :allow-delete="blk.props.allowDelete" :project-dicts="projectDicts" @update:modelValue="$emit('sub-update', $event)" @cell-change="$emit('sub-cell', $event)" />
    </div>
    <div v-else class="rt-detail-grid">
      <div v-for="df in blk.props.displayFields || blk.props.columns || []" :key="df" class="rt-detail-item">
        <span>{{ getFieldLabel(page, df) }}：</span><strong>{{ formState[df] ?? displayedRows[0]?.[df] ?? '-' }}</strong>
      </div>
    </div>
  </div>
</template>
<script setup lang="ts">
import type { ProjectDictItem } from '../../api/pdeDictClient';
import type { ActionButtonItem, PageOpenMode, PdeBlock, PdeSchema } from '../../types/pde';
import { isFieldReadonly } from '../../utils/actionRunner';
import { canReadField, canSeeButton, canWriteField, getActiveTabBlocks, getActiveTabId, getFieldLabel, getFieldObj, resolveDictTag, resolveFieldDictOptions } from '../../utils/demoPreviewRuntime';
import { isButtonVisibleByStatus } from '../../utils/workflowRunner';
import EditableSubTable from '../EditableSubTable.vue';

const props = defineProps<{
  blk: PdeBlock; page: PdeSchema; pageMode: PageOpenMode; formState: Record<string, any>;
  fieldStates: Record<string, { visible: boolean; disabled: boolean; required: boolean }>;
  filterState: Record<string, any>; displayedRows: Record<string, any>[]; selectedRowIds: any[];
  isAllSelected: boolean; projectDicts?: ProjectDictItem[]; previewRole: string; previewGroup: string;
  workflowStatus: string; isModal?: boolean;
}>();
defineEmits<{
  (e: 'trigger-button', btn: ActionButtonItem, row?: Record<string, any>): void;
  (e: 'filter-search'): void; (e: 'filter-reset'): void; (e: 'toggle-all'): void; (e: 'toggle-row', id: any): void;
  (e: 'field-trigger', fk: string, val: any, trigger: 'onChange' | 'onBlur' | 'onEnter'): void;
  (e: 'open-picker', fk: string): void; (e: 'submit-form', blk: PdeBlock): void;
  (e: 'sub-update', rows: Record<string, any>[]): void; (e: 'sub-cell', p: { rowIndex: number; fieldKey: string; value: any }): void;
  (e: 'tab-changed'): void;
}>();
const ro = (fk: string) => isFieldReadonly(getFieldObj(props.page, fk), props.pageMode, props.fieldStates[fk]?.disabled) || !canWriteField(getFieldObj(props.page, fk), props.previewRole, props.previewGroup);
const visibleCols = (cols?: string[]) => (cols || []).filter((c) => canReadField(getFieldObj(props.page, c), props.previewRole, props.previewGroup));
const visibleBtns = (list?: ActionButtonItem[]) => (list || []).filter((b) => isButtonVisibleByStatus(b, props.workflowStatus) && canSeeButton(b, props.previewRole));
const submitLabel = (blk: PdeBlock) => props.isModal ? (props.pageMode === 'edit' ? '保存修改并关闭 (PUT)' : (blk.props.submitText || '提交新增并关闭 (POST)')) : (props.pageMode === 'edit' ? '保存修改 (PUT)' : (blk.props.submitText || '提交新增 (POST)'));
</script>
<style src="./demoPreview.css" scoped></style>
