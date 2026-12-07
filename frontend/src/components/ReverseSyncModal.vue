<template>
  <div class="rsm-mask" @click.self="$emit('close')">
    <div class="rsm-panel">
      <header class="rsm-head">
        <div class="rsm-title">
          <span class="rsm-badge">⇄ 反向同步 (Code → Schema)</span>
          <strong>{{ currentPage.meta.pageName }}</strong>
        </div>
        <button type="button" class="rsm-close" @click="$emit('close')">✕</button>
      </header>
      <div class="rsm-body">
        <div class="scan-row">
          <input v-model="targetDir" placeholder="本地工程根目录，如 E:/code/demo-app" @keyup.enter="scanWorkspace" />
          <button type="button" class="scan-btn" :disabled="scanning || !targetDir.trim()" @click="scanWorkspace">
            {{ scanning ? '扫描中...' : '扫描本地工程' }}
          </button>
        </div>
        <div v-if="warnings.length" class="rsm-warn">
          <div v-for="(w, i) in warnings" :key="i">⚠ {{ w }}</div>
        </div>
        <section v-if="hooks.length" class="rsm-sec">
          <div class="sec-title">手写 Hook 清单 ({{ hooks.length }}) · 已回填按钮动作面板候选</div>
          <div class="hook-list">
            <div v-for="h in hooks" :key="`${h.source_file}#${h.name}`" class="hook-item">
              <span class="hook-kind" :class="h.kind">{{ h.kind === 'frontend' ? '前端' : '后端' }}</span>
              <code>{{ h.name }}</code>
              <small>{{ h.source_file }}<template v-if="h.signature"> · {{ h.signature }}</template></small>
            </div>
          </div>
        </section>
        <section v-if="diffReport" class="rsm-sec">
          <div class="sec-title">与本地 Schema 差异 ({{ matchedFile }}) · 补丁默认全选，取消勾选即跳过</div>
          <div class="stat-pills">
            <span class="pill add">+{{ diffReport.stats.added }} 新增</span>
            <span class="pill patch">~{{ diffReport.stats.patched }} 修改</span>
            <span class="pill move">↕{{ diffReport.stats.moved }} 位移</span>
            <span class="pill del">-{{ diffReport.stats.removed }} 删除</span>
          </div>
          <div class="patch-list">
            <label v-for="p in diffReport.patches" :key="p.id" class="patch-item">
              <input v-model="selectedIds" type="checkbox" :value="p.id" />
              <span class="patch-txt">
                <strong>[{{ OP_LABEL[p.op] || p.op }}] {{ p.title }}</strong>
                <small>{{ p.summary }}</small>
              </span>
            </label>
          </div>
          <div class="apply-row">
            <button
              v-if="role !== 'readonly'"
              type="button"
              class="apply-btn"
              :disabled="!selectedIds.length"
              @click="confirmApply"
            >
              确认合入选中变更 ({{ selectedIds.length }}/{{ diffReport.patches.length }}) · 合入前自动备份
            </button>
            <span v-else class="ro-tip">只读角色不可合入变更</span>
          </div>
        </section>
        <div v-else-if="scanned" class="rsm-empty">未扫描到与当前页 ({{ currentPage.meta.pageId }}) 匹配的本地 *.schema.json</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { apiRequest } from '../api/client';
import type { PdeSchema } from '../types/pde';
import { applySelectedPatches, diffPageSchemas, type SchemaDiffReport } from '../utils/schemaVersionDiff';

interface ScannedHook { name: string; source_file: string; kind: string; signature: string }
interface ScannedSchema { page_id: string; page_name: string; source_file: string; schema_json: PdeSchema }
interface ScanResponse { target_root: string; hooks: ScannedHook[]; schemas: ScannedSchema[]; warnings: string[] }

const props = defineProps<{ token: string; currentPage: PdeSchema; allPages: PdeSchema[]; role: string }>();
const emit = defineEmits<{
  close: [];
  'hooks-loaded': [hooks: ScannedHook[]];
  'apply-local-schema': [nextSchema: PdeSchema];
}>();

const OP_LABEL: Record<string, string> = { add: '新增', patch: '修改', remove: '删除', move: '位移' };
const targetDir = ref('');
const scanning = ref(false);
const scanned = ref(false);
const warnings = ref<string[]>([]);
const hooks = ref<ScannedHook[]>([]);
const matchedFile = ref('');
const diffReport = ref<SchemaDiffReport | null>(null);
const selectedIds = ref<string[]>([]);

const scanWorkspace = async () => {
  if (scanning.value || !targetDir.value.trim()) return;
  scanning.value = true;
  scanned.value = false;
  diffReport.value = null;
  warnings.value = [];
  hooks.value = [];
  try {
    const resp = await apiRequest<ScanResponse>('/api/v1/pde/reverse-sync-from-local', {
      method: 'POST',
      token: props.token,
      body: { target_dir: targetDir.value.trim() },
    });
    hooks.value = resp.hooks || [];
    warnings.value = resp.warnings || [];
    scanned.value = true;
    emit('hooks-loaded', hooks.value);
    const matched = (resp.schemas || []).find((s) => s.page_id === props.currentPage.meta.pageId);
    if (matched) {
      matchedFile.value = matched.source_file;
      const report = diffPageSchemas(props.currentPage, matched.schema_json, props.allPages);
      diffReport.value = report;
      selectedIds.value = report.patches.map((p) => p.id);
    }
  } catch (err) {
    warnings.value = [err instanceof Error ? err.message : String(err)];
  } finally {
    scanning.value = false;
  }
};

const confirmApply = () => {
  if (!diffReport.value || props.role === 'readonly') return;
  const chosen = diffReport.value.patches.filter((p) => selectedIds.value.includes(p.id));
  emit('apply-local-schema', applySelectedPatches(props.currentPage, chosen));
};
</script>

<style scoped>
.rsm-mask { position: fixed; inset: 0; background: rgba(15, 23, 42, 0.45); display: flex; align-items: center; justify-content: center; z-index: 1500; }
.rsm-panel { width: 640px; max-height: 78vh; background: #fff; border-radius: 12px; display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 12px 40px rgba(15, 23, 42, 0.3); }
.rsm-head { display: flex; justify-content: space-between; align-items: center; padding: 10px 14px; border-bottom: 1px solid #e2e8f0; }
.rsm-title { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.rsm-badge { background: #0f172a; color: #38bdf8; padding: 3px 8px; border-radius: 999px; font-size: 11px; }
.rsm-close { border: none; background: transparent; cursor: pointer; font-size: 14px; color: #64748b; }
.rsm-body { padding: 12px 14px; overflow: auto; display: flex; flex-direction: column; gap: 12px; font-size: 12px; }
.scan-row { display: flex; gap: 6px; }
.scan-row input { flex: 1; padding: 6px 8px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; }
.scan-btn { padding: 6px 12px; background: #2563eb; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-size: 12px; white-space: nowrap; }
.scan-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.rsm-warn { background: #fffbeb; border: 1px solid #f59e0b; color: #b45309; border-radius: 6px; padding: 6px 8px; }
.rsm-sec { display: flex; flex-direction: column; gap: 6px; }
.sec-title { font-weight: 600; color: #1e293b; }
.hook-list { display: flex; flex-direction: column; gap: 4px; max-height: 160px; overflow: auto; }
.hook-item { display: flex; align-items: center; gap: 6px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 4px; padding: 4px 6px; }
.hook-kind { font-size: 10px; padding: 1px 5px; border-radius: 999px; flex-shrink: 0; }
.hook-kind.frontend { background: #dbeafe; color: #1d4ed8; }
.hook-kind.backend { background: #dcfce7; color: #15803d; }
.hook-item small { color: #64748b; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.stat-pills { display: flex; gap: 6px; }
.pill { padding: 2px 8px; border-radius: 999px; font-size: 11px; }
.pill.add { background: #dcfce7; color: #15803d; }
.pill.patch { background: #fef3c7; color: #b45309; }
.pill.move { background: #e0e7ff; color: #4338ca; }
.pill.del { background: #fee2e2; color: #dc2626; }
.patch-list { display: flex; flex-direction: column; gap: 4px; max-height: 220px; overflow: auto; }
.patch-item { display: flex; gap: 6px; align-items: flex-start; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 4px; padding: 5px 6px; cursor: pointer; }
.patch-item input { width: auto; margin-top: 2px; }
.patch-txt { display: flex; flex-direction: column; gap: 2px; }
.patch-txt small { color: #64748b; }
.apply-row { display: flex; justify-content: flex-end; }
.apply-btn { padding: 7px 12px; background: #059669; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-size: 12px; font-weight: 600; }
.apply-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.ro-tip { color: #94a3b8; font-size: 11px; }
.rsm-empty { color: #94a3b8; text-align: center; padding: 16px; }
</style>
