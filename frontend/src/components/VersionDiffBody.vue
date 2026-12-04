<template>
  <div class="vdb-wrap">
    <div v-if="viewMode === 'patches'" class="patch-list">
      <div v-if="!report.patches.length" class="empty-diff">两个版本内容完全一致，无差异项。</div>
      <label v-for="item in report.patches" :key="item.id" class="patch-card" :class="item.op">
        <input type="checkbox" :checked="selectedIds.includes(item.id)" @change="$emit('toggle-patch', item.id)" />
        <div class="patch-main">
          <div class="patch-top">
            <span class="op-badge" :class="item.op">{{ opLabel[item.op] }}</span>
            <strong>{{ item.title }}</strong>
            <span class="patch-sum">{{ item.summary }}</span>
          </div>
          <pre class="patch-detail">{{ item.detailLines.join('\n') }}</pre>
        </div>
      </label>
    </div>

    <div v-else class="code-diff-box">
      <div
        v-for="(row, idx) in activeCodeRows"
        :key="idx"
        class="diff-line"
        :class="row.type"
      >
        <span class="ln">{{ row.oldLine ?? '' }}</span>
        <span class="ln">{{ row.newLine ?? '' }}</span>
        <span class="sign">{{ row.type === 'add' ? '+' : row.type === 'del' ? '-' : ' ' }}</span>
        <span class="txt">{{ row.text }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { SchemaDiffReport } from '../utils/schemaVersionDiff';

const props = defineProps<{
  report: SchemaDiffReport;
  viewMode: 'patches' | 'vue' | 'sql';
  selectedIds: string[];
}>();

defineEmits<{ (e: 'toggle-patch', id: string): void }>();

const opLabel: Record<string, string> = {
  add: '+ 新增',
  patch: '~ 修改',
  remove: '- 删除',
  move: '↕ 位移',
};

const activeCodeRows = computed(() =>
  props.viewMode === 'sql' ? props.report.backendSqlDiff : props.report.vueCodeDiff
);
</script>

<style scoped>
.vdb-wrap { flex: 1; overflow: auto; padding: 14px; background: #f8fafc; }
.patch-list { display: flex; flex-direction: column; gap: 10px; }
.empty-diff { padding: 36px; text-align: center; color: #64748b; background: #fff; border-radius: 8px; border: 1px dashed #cbd5e1; }
.patch-card { display: flex; align-items: flex-start; gap: 10px; padding: 10px 12px; background: #fff; border: 1px solid #e2e8f0; border-left: 4px solid #3b82f6; border-radius: 8px; cursor: pointer; }
.patch-card.add { border-left-color: #10b981; }
.patch-card.remove { border-left-color: #ef4444; }
.patch-card.move { border-left-color: #f59e0b; }
.patch-main { flex: 1; min-width: 0; }
.patch-top { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 13px; }
.patch-sum { font-size: 12px; color: #64748b; }
.op-badge { padding: 1px 6px; border-radius: 4px; font-size: 11px; font-weight: 700; }
.op-badge.add { background: #dcfce7; color: #15803d; }
.op-badge.patch { background: #dbeafe; color: #1d4ed8; }
.op-badge.remove { background: #fee2e2; color: #b91c1c; }
.op-badge.move { background: #fef3c7; color: #b45309; }
.patch-detail { margin: 6px 0 0; font-size: 12px; font-family: monospace; color: #334155; background: #f1f5f9; padding: 6px 8px; border-radius: 5px; white-space: pre-wrap; }
.code-diff-box { background: #0f172a; color: #e2e8f0; border-radius: 8px; padding: 8px 0; font-family: ui-monospace, monospace; font-size: 12px; overflow-x: auto; }
.diff-line { display: flex; padding: 1px 12px; white-space: pre; }
.diff-line.add { background: rgba(16, 185, 129, 0.2); color: #6ee7b7; }
.diff-line.del { background: rgba(239, 68, 68, 0.22); color: #fca5a5; }
.ln { width: 36px; color: #64748b; user-select: none; flex-shrink: 0; }
.sign { width: 16px; font-weight: 700; flex-shrink: 0; }
.txt { flex: 1; }
</style>
