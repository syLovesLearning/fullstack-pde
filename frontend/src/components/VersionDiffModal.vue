<template>
  <div class="vdm-mask" @click.self="$emit('close')">
    <div class="vdm-panel">
      <header class="vdm-head">
        <div class="vdm-title">
          <span class="vdm-badge">版本管理 & Vue 增量 Diff</span>
          <strong>{{ currentPage.meta.pageName }}</strong>
        </div>
        <div class="vdm-actions">
          <button type="button" class="vdm-btn" @click="$emit('create-snapshot', snapshotNote)">+ 保存当前为新快照</button>
          <button
            v-if="selectedPatchIds.length && role !== 'readonly'"
            type="button"
            class="vdm-btn primary"
            @click="handleApplyPatches"
          >
            ⚡ 应用选中变更 ({{ selectedPatchIds.length }}) 到当前页
          </button>
          <button type="button" class="vdm-close" @click="$emit('close')">✕</button>
        </div>
      </header>

      <div class="vdm-body">
        <aside class="vdm-sidebar">
          <div class="vdm-sec-hdr">保存当前为新快照</div>
          <div class="save-area">
            <input v-model="snapshotNote" class="snap-input" placeholder="快照备注（可选）" />
            <div class="quick-tags">
              <button v-for="tag in QUICK_TAGS" :key="tag" type="button" class="quick-tag" :class="{ on: snapshotNote === tag }" @click="snapshotNote = tag">{{ tag }}</button>
            </div>
          </div>
          <div class="vdm-sec-hdr">选择对比版本（A 基准 → B 目标）</div>
          <div class="ver-row" :class="{ active: targetId === '__CURRENT__' }">
            <div class="ver-meta">
              <strong>当前工作区 (v{{ currentPage.meta.version }})</strong>
              <small>实时编辑草稿</small>
            </div>
            <div class="ver-picks">
              <button type="button" class="tag-btn" :class="{ on: baseId === '__CURRENT__' }" @click="baseId = '__CURRENT__'">A</button>
              <button type="button" class="tag-btn" :class="{ on: targetId === '__CURRENT__' }" @click="targetId = '__CURRENT__'">B</button>
            </div>
          </div>

          <div v-for="(v, vIdx) in versions" :key="v.id" class="ver-row" :class="{ active: baseId === v.id || targetId === v.id }">
            <div class="ver-meta">
              <strong>v{{ v.version }}</strong>
              <span class="v-note">{{ v.note || '历史快照' }}</span>
              <small>{{ v.created_at }}</small>
              <small class="ver-summary">{{ versionSummary(vIdx) }}</small>
            </div>
            <div class="ver-picks">
              <button type="button" class="tag-btn" :class="{ on: baseId === v.id }" title="设为对比基准 A" @click="baseId = v.id">A</button>
              <button type="button" class="tag-btn" :class="{ on: targetId === v.id }" title="设为对比目标 B" @click="targetId = v.id">B</button>
              <button v-if="role !== 'readonly'" type="button" class="rb-btn" @click="$emit('rollback', v.id)">回滚</button>
            </div>
          </div>
        </aside>

        <main class="vdm-main">
          <div class="vdm-toolbar">
            <div class="stat-pills">
              <span class="pill add">+{{ report.stats.added }} 新增</span>
              <span class="pill patch">~{{ report.stats.patched }} 修改</span>
              <span class="pill move">↕{{ report.stats.moved }} 位移</span>
              <span class="pill del">-{{ report.stats.removed }} 删除</span>
            </div>
            <div class="mode-tabs">
              <button type="button" :class="{ active: viewMode === 'patches' }" @click="viewMode = 'patches'">变更清单 (推荐)</button>
              <button type="button" :class="{ active: viewMode === 'vue' }" @click="viewMode = 'vue'">Vue3 源码对比</button>
              <button type="button" :class="{ active: viewMode === 'sql' }" @click="viewMode = 'sql'">DDL 源码对比</button>
            </div>
          </div>

          <VersionDiffBody
            :report="report"
            :view-mode="viewMode"
            :selected-ids="selectedPatchIds"
            @toggle-patch="togglePatch"
          />
        </main>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import type { PdeSchema, PdeVersionItem } from '../types/pde';
import { applySelectedPatches, diffPageSchemas } from '../utils/schemaVersionDiff';
import VersionDiffBody from './VersionDiffBody.vue';

const props = defineProps<{
  currentPage: PdeSchema;
  allPages: PdeSchema[];
  versions: PdeVersionItem[];
  role: string;
}>();

const emit = defineEmits<{
  (e: 'close'): void;
  (e: 'create-snapshot', note?: string): void;
  (e: 'rollback', versionId: string): void;
  (e: 'apply-patched-schema', nextSchema: PdeSchema): void;
}>();

const baseId = ref<string>(props.versions[0]?.id || '__CURRENT__');
const targetId = ref<string>('__CURRENT__');
const viewMode = ref<'patches' | 'vue' | 'sql'>('patches');
const selectedPatchIds = ref<string[]>([]);
const QUICK_TAGS = ['初稿', '评审定稿', 'AI改前备份'];
const snapshotNote = ref('');

const statsOf = (s: PdeSchema) => ({ f: (s.domainModel?.entities || []).reduce((m, e) => m + (e.fields?.length || 0), 0), b: (s.blocks?.length || 0) + (s.screenView?.blocks?.length || 0) });

const versionSummary = (idx: number) => {
  const cur = statsOf(props.versions[idx]?.schema_json || props.currentPage);
  const prev = statsOf(idx === 0 ? props.currentPage : props.versions[idx - 1]?.schema_json || props.currentPage);
  const fmt = (d: number) => (d > 0 ? `+${d}` : String(d));
  return `fields: ${cur.f} 个 · blocks: ${cur.b} 块 · ${idx === 0 ? '较当前' : '较上一版'} ${fmt(cur.f - prev.f)} / ${fmt(cur.b - prev.b)}`;
};

watch(
  () => props.versions,
  (list) => {
    if (list.length && baseId.value === '__CURRENT__') baseId.value = list[0].id;
  },
  { immediate: true }
);

const resolveSchema = (id: string): PdeSchema =>
  id === '__CURRENT__' ? props.currentPage : props.versions.find((v) => v.id === id)?.schema_json || props.currentPage;

const report = computed(() => diffPageSchemas(resolveSchema(baseId.value), resolveSchema(targetId.value), props.allPages));

watch(
  report,
  (rep) => {
    selectedPatchIds.value = rep.patches.map((p) => p.id);
  },
  { immediate: true }
);

const togglePatch = (id: string) => {
  selectedPatchIds.value = selectedPatchIds.value.includes(id)
    ? selectedPatchIds.value.filter((x) => x !== id)
    : [...selectedPatchIds.value, id];
};

const handleApplyPatches = () => {
  const chosen = report.value.patches.filter((p) => selectedPatchIds.value.includes(p.id));
  if (!chosen.length) return;
  const next = applySelectedPatches(props.currentPage, chosen);
  emit('apply-patched-schema', next);
};
</script>

<style scoped>
.vdm-mask { position: fixed; inset: 0; background: rgba(15, 23, 42, 0.65); z-index: 1250; display: flex; align-items: center; justify-content: center; padding: 20px; }
.vdm-panel { width: 100%; max-width: 1240px; height: 86vh; background: #fff; border-radius: 12px; display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35); }
.vdm-head { display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; border-bottom: 1px solid #e2e8f0; background: #f8fafc; }
.vdm-title { display: flex; align-items: center; gap: 10px; font-size: 14px; }
.vdm-badge { background: #4f46e5; color: #fff; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 600; }
.vdm-actions { display: flex; align-items: center; gap: 8px; }
.vdm-btn { padding: 6px 12px; border: 1px solid #cbd5e1; background: #fff; border-radius: 6px; font-size: 12px; cursor: pointer; font-weight: 500; }
.vdm-btn.primary { background: #10b981; color: #052e16; border-color: #059669; font-weight: 600; }
.vdm-close { border: none; background: transparent; font-size: 16px; cursor: pointer; color: #64748b; padding: 4px 8px; }
.vdm-body { flex: 1; display: flex; overflow: hidden; }
.vdm-sidebar { width: 310px; border-right: 1px solid #e2e8f0; background: #f8fafc; padding: 12px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; }
.vdm-sec-hdr { font-size: 11px; font-weight: 700; color: #475569; margin-bottom: 2px; }
.save-area { display: flex; flex-direction: column; gap: 6px; padding: 8px; background: #fff; border: 1px dashed #cbd5e1; border-radius: 8px; }
.snap-input { padding: 5px 8px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; }
.quick-tags { display: flex; gap: 4px; flex-wrap: wrap; }
.quick-tag { padding: 2px 8px; border: 1px solid #cbd5e1; background: #f8fafc; border-radius: 999px; font-size: 11px; cursor: pointer; }
.quick-tag.on { background: #4f46e5; color: #fff; border-color: #4f46e5; }
.ver-summary { color: #6366f1; font-size: 10px; }
.ver-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 8px 10px; background: #fff; border: 1px solid #e2e8f0; border-radius: 8px; }
.ver-row.active { border-color: #6366f1; background: #eef2ff; }
.ver-meta { display: flex; flex-direction: column; gap: 2px; min-width: 0; font-size: 12px; }
.v-note { color: #475569; font-size: 11px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ver-meta small { color: #94a3b8; font-size: 10px; }
.ver-picks { display: flex; align-items: center; gap: 4px; flex-shrink: 0; }
.tag-btn { width: 22px; height: 22px; border-radius: 4px; border: 1px solid #cbd5e1; background: #fff; font-size: 11px; font-weight: 700; cursor: pointer; }
.tag-btn.on { background: #4f46e5; color: #fff; border-color: #4f46e5; }
.rb-btn { padding: 2px 6px; border: 1px solid #cbd5e1; background: #fff; border-radius: 4px; font-size: 11px; cursor: pointer; }
.vdm-main { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
.vdm-toolbar { display: flex; justify-content: space-between; align-items: center; padding: 10px 14px; border-bottom: 1px solid #e2e8f0; background: #fff; }
.stat-pills { display: flex; gap: 8px; }
.pill { padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; }
.pill.add { background: #dcfce7; color: #15803d; }
.pill.patch { background: #dbeafe; color: #1d4ed8; }
.pill.move { background: #fef3c7; color: #b45309; }
.pill.del { background: #fee2e2; color: #b91c1c; }
.mode-tabs { display: flex; gap: 4px; background: #f1f5f9; padding: 3px; border-radius: 6px; }
.mode-tabs button { border: none; background: transparent; padding: 4px 10px; font-size: 12px; border-radius: 4px; cursor: pointer; color: #475569; }
.mode-tabs button.active { background: #fff; color: #0f172a; font-weight: 600; box-shadow: 0 1px 2px rgba(0,0,0,0.08); }
</style>
