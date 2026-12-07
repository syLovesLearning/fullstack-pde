<template>
  <div class="subpage-modal-mask" @click.self="$emit('close')">
    <div class="subpage-modal">
      <div class="sm-head">
        <div class="sm-title-row">
          <span class="demo-badge">子页面弹窗</span>
          <strong>{{ modal.page.meta.pageName }}</strong>
          <div class="mode-pills dark-text">
            <button type="button" :class="{ active: modal.mode === 'create' }" @click="$emit('switch-mode', 'create')">新增态</button>
            <button type="button" :class="{ active: modal.mode === 'edit' }" @click="$emit('switch-mode', 'edit')">编辑态</button>
            <button type="button" :class="{ active: modal.mode === 'view' }" @click="$emit('switch-mode', 'view')">只读态</button>
          </div>
          <small class="sm-params">入参: {{ JSON.stringify(modal.params) }}</small>
        </div>
        <button type="button" class="del-sm-btn" @click="$emit('close')">← 返回 / 关闭</button>
      </div>
      <div class="sm-body">
        <DemoBlockStage
          v-for="blk in modal.page.blocks" :key="blk.id" :blk="blk"
          :page="modal.page" :page-mode="modal.mode" :form-state="modal.formState" :field-states="modal.fieldStates"
          :filter-state="{}" :displayed-rows="[]" :selected-row-ids="[]" :is-all-selected="false"
          :project-dicts="projectDicts" :preview-role="previewRole" :preview-group="previewGroup"
          :workflow-status="String(modal.formState.status || '')" :is-modal="true"
          @field-trigger="(fk, v, t) => $emit('field-trigger', fk, v, t)"
          @open-picker="$emit('open-picker', $event)"
          @submit-form="$emit('submit-form', $event)"
          @sub-update="$emit('sub-update', $event)"
          @sub-cell="$emit('sub-cell', $event)"
          @tab-changed="$emit('tab-changed')"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { ProjectDictItem } from '../../api/pdeDictClient';
import type { PageOpenMode, PdeBlock, PdeSchema } from '../../types/pde';
import DemoBlockStage from './DemoBlockStage.vue';

export interface ModalStackItem {
  page: PdeSchema;
  mode: PageOpenMode;
  rowId?: any;
  sourceRow: Record<string, any>;
  params: Record<string, any>;
  formState: Record<string, any>;
  fieldStates: Record<string, { visible: boolean; disabled: boolean; required: boolean }>;
}

defineProps<{
  modal: ModalStackItem;
  projectDicts?: ProjectDictItem[];
  previewRole: string;
  previewGroup: string;
}>();

defineEmits<{
  (e: 'close'): void;
  (e: 'switch-mode', mode: PageOpenMode): void;
  (e: 'field-trigger', fk: string, val: any, trigger: 'onChange' | 'onBlur' | 'onEnter'): void;
  (e: 'open-picker', fk: string): void;
  (e: 'submit-form', blk: PdeBlock): void;
  (e: 'sub-update', rows: Record<string, any>[]): void;
  (e: 'sub-cell', payload: { rowIndex: number; fieldKey: string; value: any }): void;
  (e: 'tab-changed'): void;
}>();
</script>

<style src="./demoPreview.css" scoped></style>
