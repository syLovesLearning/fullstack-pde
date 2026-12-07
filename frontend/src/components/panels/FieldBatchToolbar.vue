<template>
  <div v-if="selectedCount > 0" class="fbt-bar">
    <span class="fbt-count">已选 {{ selectedCount }} 项</span>
    <button class="fbt-btn ghost" title="清空多选" @click="emit('clearSelection')">清空</button>
    <span class="fbt-sep"></span>
    <select v-model="groupChoice" class="fbt-inp w90" title="选择已有分区">
      <option value="">选择分区…</option>
      <option v-for="g in groupSuggestions" :key="g" :value="g">{{ g }}</option>
    </select>
    <input v-model="groupInput" class="fbt-inp" placeholder="输入新分区名" @keyup.enter="applyGroup" />
    <button class="fbt-btn" @click="applyGroup">应用分区</button>
    <span class="fbt-sep"></span>
    <select class="fbt-inp w90" :value="''" title="批量修改字段状态" @change="onStatusChange">
      <option value="" disabled>改状态…</option>
      <option value="confirmed">已确认</option>
      <option value="pending_api">待接口</option>
      <option value="pending_confirm">待确认</option>
      <option value="deprecated">废弃</option>
    </select>
    <button class="fbt-btn" @click="emit('setRequired', true)">设为必填</button>
    <button class="fbt-btn" @click="emit('setRequired', false)">设为选填</button>
    <span class="fbt-sep"></span>
    <select v-model="targetBlockId" class="fbt-inp w120" title="选择目标区块">
      <option value="" disabled>目标区块…</option>
      <option v-for="b in bindableBlocks" :key="b.id" :value="b.id">{{ b.title }}（{{ b.type }}）</option>
    </select>
    <button class="fbt-btn primary" @click="bindBlock">+ 批量绑定</button>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import type { FieldStatusState, PdeBlock } from '../../types/pde';

const props = defineProps<{
  selectedCount: number;
  blocks: PdeBlock[];
  groupSuggestions: string[];
}>();

const emit = defineEmits<{
  (e: 'setGroup', group: string): void;
  (e: 'setStatus', status: FieldStatusState): void;
  (e: 'setRequired', val: boolean): void;
  (e: 'bindToBlock', blockId: string): void;
  (e: 'clearSelection'): void;
}>();

const BINDABLE_TYPES: string[] = ['FilterBar', 'DataTable', 'FormSection', 'DetailCard'];
const bindableBlocks = computed(() => props.blocks.filter((b) => BINDABLE_TYPES.includes(b.type)));

const groupChoice = ref('');
const groupInput = ref('');
const targetBlockId = ref('');

const applyGroup = () => {
  const group = (groupInput.value.trim() || groupChoice.value).trim();
  if (!group) return;
  emit('setGroup', group);
  groupInput.value = '';
  groupChoice.value = '';
};
const onStatusChange = (e: Event) => {
  const el = e.target as HTMLSelectElement;
  if (!el.value) return;
  emit('setStatus', el.value as FieldStatusState);
  el.value = '';
};
const bindBlock = () => {
  if (!targetBlockId.value) return;
  emit('bindToBlock', targetBlockId.value);
  targetBlockId.value = '';
};
</script>

<style scoped>
.fbt-bar { display: flex; align-items: center; flex-wrap: wrap; gap: 4px; background: #eff6ff; border: 1px solid #93c5fd; border-radius: 8px; padding: 6px 8px; font-size: 11px; flex-shrink: 0; }
.fbt-count { font-weight: 700; color: #1d4ed8; white-space: nowrap; }
.fbt-btn { border: 1px solid #93c5fd; background: #fff; color: #1d4ed8; border-radius: 4px; padding: 3px 7px; font-size: 11px; cursor: pointer; white-space: nowrap; }
.fbt-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; font-weight: 600; }
.fbt-btn.ghost { color: #64748b; border-color: #cbd5e1; }
.fbt-inp { width: 110px; padding: 3px 5px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 11px; background: #fff; }
.fbt-inp.w90 { width: 92px; }
.fbt-inp.w120 { width: 130px; }
.fbt-sep { width: 1px; height: 16px; background: #cbd5e1; margin: 0 2px; }
</style>
