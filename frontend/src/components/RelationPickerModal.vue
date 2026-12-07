<template>
  <div v-if="visible" class="rpm-mask" @click.self="emit('close')">
    <div class="rpm-panel">
      <header class="rpm-head">
        <strong>{{ title || `选择${targetTable} 主数据` }}</strong>
        <button type="button" class="rpm-close" @click="emit('close')">✕</button>
      </header>
      <div class="rpm-toolbar">
        <input v-model="keyword" class="rpm-search" placeholder="输入关键字检索（编码/名称）" />
        <span class="rpm-count">共 {{ filteredRows.length }} 条</span>
      </div>
      <div class="rpm-body">
        <table class="rpm-table">
          <thead>
            <tr>
              <th>编码</th>
              <th>名称</th>
              <th>层级</th>
              <th>状态</th>
              <th class="rpm-op-th">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="row in filteredRows"
              :key="String(row[valueKey])"
              :class="{ picked: row[valueKey] === pickedKey }"
              @click="pickRow(row)"
            >
              <td>{{ row.code }}</td>
              <td>{{ row[displayKey] ?? row.name }}</td>
              <td>{{ row.level }}</td>
              <td>
                <span class="rpm-status" :class="String(row.status).includes('停') || String(row.status).includes('禁') ? 'off' : 'on'">{{ row.status }}</span>
              </td>
              <td class="rpm-op-td">
                <button type="button" class="rpm-pick" @click.stop="pickRow(row)">选择</button>
              </td>
            </tr>
            <tr v-if="!filteredRows.length">
              <td colspan="5" class="rpm-empty">无匹配主数据，可调整关键字后重试</td>
            </tr>
          </tbody>
        </table>
      </div>
      <footer class="rpm-foot">
        <span class="rpm-hint">点击行或「选择」按钮回填关联字段（visible 由父组件受控）</span>
        <button type="button" class="rpm-cancel" @click="emit('close')">取消</button>
      </footer>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';

/**
 * 006b: 关联主数据弹窗选择器（relation_picker）。
 * - 无外部 rows 时自动生成 6 条带 id/code/name/level/status 的仿真主数据；
 * - 支持关键字实时筛选；点击行或「选择」按钮触发 select（由父组件关闭弹窗）。
 */
const props = defineProps<{
  visible: boolean;
  title?: string;
  targetTable: string;
  valueField?: string;
  displayField?: string;
  rows?: Record<string, any>[];
}>();

const emit = defineEmits<{
  (e: 'close'): void;
  (e: 'select', row: Record<string, any>): void;
}>();

const SIM_ROWS: Record<string, any>[] = [
  { id: 'MD-0001', code: 'MD-0001', name: '主数据样例一（华东）', level: 'A', status: '启用' },
  { id: 'MD-0002', code: 'MD-0002', name: '主数据样例二（华南）', level: 'B', status: '启用' },
  { id: 'MD-0003', code: 'MD-0003', name: '主数据样例三（华北）', level: 'A', status: '停用' },
  { id: 'MD-0004', code: 'MD-0004', name: '主数据样例四（西南）', level: 'C', status: '启用' },
  { id: 'MD-0005', code: 'MD-0005', name: '主数据样例五（东北）', level: 'B', status: '启用' },
  { id: 'MD-0006', code: 'MD-0006', name: '主数据样例六（西北）', level: 'C', status: '停用' },
];

const keyword = ref('');
const pickedKey = ref<any>(null);
const valueKey = computed(() => props.valueField || 'id');
const displayKey = computed(() => props.displayField || 'name');

watch(
  () => props.visible,
  (v) => {
    if (v) {
      keyword.value = '';
      pickedKey.value = null;
    }
  }
);

const effectiveRows = computed(() => (props.rows?.length ? props.rows : SIM_ROWS));

const filteredRows = computed(() => {
  const kw = keyword.value.trim().toLowerCase();
  if (!kw) return effectiveRows.value;
  return effectiveRows.value.filter((r) =>
    ['code', 'name', 'level', 'status'].some((k) => String(r[k] ?? '').toLowerCase().includes(kw))
  );
});

const pickRow = (row: Record<string, any>) => {
  pickedKey.value = row[valueKey.value];
  emit('select', row);
};
</script>

<style scoped>
.rpm-mask { position: fixed; inset: 0; z-index: 140; background: rgba(15, 23, 42, 0.55); display: flex; align-items: center; justify-content: center; }
.rpm-panel { width: 620px; max-width: 92vw; max-height: 80vh; background: #fff; border-radius: 10px; display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3); }
.rpm-head { display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; background: #f8fafc; border-bottom: 1px solid #e2e8f0; color: #0f172a; }
.rpm-close { border: none; background: transparent; color: #64748b; font-size: 14px; cursor: pointer; }
.rpm-close:hover { color: #ef4444; }
.rpm-toolbar { display: flex; align-items: center; gap: 10px; padding: 10px 16px; }
.rpm-search { flex: 1; padding: 7px 10px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; }
.rpm-count { font-size: 12px; color: #64748b; white-space: nowrap; }
.rpm-body { flex: 1; overflow: auto; padding: 0 16px; }
.rpm-table { width: 100%; border-collapse: collapse; font-size: 12px; }
.rpm-table th, .rpm-table td { border: 1px solid #e2e8f0; padding: 7px 10px; text-align: left; }
.rpm-table th { background: #f8fafc; color: #334155; font-weight: 600; }
.rpm-table tbody tr { cursor: pointer; }
.rpm-table tbody tr:hover { background: #eff6ff; }
.rpm-table tbody tr.picked { background: #dbeafe; }
.rpm-op-th, .rpm-op-td { width: 72px; text-align: center; }
.rpm-status { padding: 1px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; }
.rpm-status.on { background: #dcfce7; color: #166534; }
.rpm-status.off { background: #fee2e2; color: #991b1b; }
.rpm-pick { padding: 2px 10px; border: 1px solid #2563eb; background: #eff6ff; color: #1d4ed8; border-radius: 4px; cursor: pointer; font-size: 11px; }
.rpm-empty { text-align: center; color: #94a3b8; padding: 20px !important; }
.rpm-foot { display: flex; justify-content: space-between; align-items: center; padding: 10px 16px; border-top: 1px solid #e2e8f0; }
.rpm-hint { font-size: 11px; color: #94a3b8; }
.rpm-cancel { padding: 5px 14px; border: 1px solid #cbd5e1; background: #fff; color: #475569; border-radius: 6px; cursor: pointer; font-size: 12px; }
</style>
