<template>
  <div class="cg-mask" @click.self="$emit('close')">
    <div class="cg-modal">
      <header class="cg-head">
        <div class="cg-title">
          <span class="cg-badge">Vue 3 + TS + Element Plus</span>
          <strong>前端脚手架与三文件共生代码生成器</strong>
          <small>覆盖 *.generated.vue & *.schema.json ｜ 永不覆盖 *.logic.ts</small>
        </div>
        <div class="cg-actions">
          <button type="button" class="cg-btn" @click="downloadZip('runtime_only')" title="仅更新前端 pde-runtime 公共基建">
            🔄 仅更新前端基建
          </button>
          <button type="button" class="cg-btn" @click="downloadZip('project')" title="底座骨架与增量代码已分离；仅在首次新建空项目时下载">
            🏗️ 独立底座骨架 (.zip)
          </button>
          <button type="button" class="cg-btn primary" @click="downloadZip('safe_incremental')" title="包含前后端全部生成代码 + _logic_stubs + _service_stubs + sync_from_downloads.py，直接解压执行 python3 sync_from_downloads.py">
            📦 下载全栈增量包 (1个Zip解开用)
          </button>
          <button type="button" class="cg-close" @click="$emit('close')">✕</button>
        </div>
      </header>

      <div class="local-sync-bar">
        <span class="ls-lbl">本地维护目录：</span>
        <input v-model="localTargetDir" class="ls-input" placeholder="/Users/shenyang/Desktop/Ai study/biz-workbench" />
        <button type="button" class="ls-btn" :disabled="syncing" @click="syncDirectlyToLocal">
          {{ syncing ? '同步中...' : '🚀 一键安全同步到本地 + 归档 Zip' }}
        </button>
        <span v-if="syncReport" class="ls-report">{{ syncReport }}</span>
      </div>

      <div class="cg-body">
        <aside class="cg-tree">
          <div class="tree-sec-title">各页面独立目录三文件</div>
          <button
            v-for="item in pageFileItems"
            :key="item.path"
            type="button"
            class="tree-item"
            :class="{ active: selectedPath === item.path }"
            @click="selectedPath = item.path"
          >
            <span class="f-tag" :class="item.tagClass">{{ item.tag }}</span>
            <span class="f-name">{{ item.shortName }}</span>
          </button>

          <div class="tree-sec-title" style="margin-top: 12px;">后端代码 & 同步基建</div>
          <button
            v-for="item in runtimeFileItems"
            :key="item.path"
            type="button"
            class="tree-item"
            :class="{ active: selectedPath === item.path }"
            @click="selectedPath = item.path"
          >
            <span class="f-tag" :class="item.tagClass">{{ item.tag }}</span>
            <span class="f-name">{{ item.shortName }}</span>
          </button>
        </aside>

        <section class="cg-editor">
          <div class="ed-bar">
            <code>{{ selectedPath }}</code>
            <div class="ed-ops">
              <span v-if="selectedPath.endsWith('.logic.ts') || selectedPath.endsWith('_service.py')" class="safe-tip">🛡️ 永不覆盖：仅首次初始化生成，手写复杂逻辑沉淀于此</span>
              <span v-else-if="selectedPath.includes('pde-runtime/')" class="fw-tip">🔧 框架基建：随 PDE 迭代统一升级，全页面共享</span>
              <span v-else class="gen-tip">⚡ 自动覆盖：AI 修改布局或字段后重新导出直接覆盖</span>
              <button type="button" class="copy-code-btn" @click="copyCurrentCode">{{ copied ? '✓ 已复制' : '📋 复制代码' }}</button>
            </div>
          </div>
          <pre class="code-view"><code>{{ allFiles[selectedPath] || '' }}</code></pre>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import type { PdeSchema } from '../types/pde';
import type { ProjectDictItem } from '../api/pdeDictClient';
import {
  generateCoreRuntimeFiles,
  buildPageNodeBundle,
  generateModuleFolderBundles,
  generatePageTriplet,
  generateProjectScaffoldBundle,
  generateSafeIncrementalBundle,
} from '../utils/frontendExporter';
import { generateBackendPageFiles } from '../utils/backendExporter';
import { apiRequest } from '../api/client';
import type { ProjectSqlModels } from '../utils/backendRelationExporter';

const props = defineProps<{
  token: string;
  currentPage: PdeSchema;
  allPages: PdeSchema[];
  projectDicts?: ProjectDictItem[];
  projectId?: string;
}>();

defineEmits<{ (e: 'close'): void }>();

// 005c: 项目级 SQL 多表关系模型（优先显式 projectId，回退当前页 meta.projectId；拉取失败静默回退空模型）
const sqlModels = ref<ProjectSqlModels | undefined>(undefined);

onMounted(async () => {
  const pid = props.projectId || props.currentPage.meta.projectId;
  if (!pid) return;
  try {
    const data = await apiRequest<{ tables?: ProjectSqlModels['tables']; relations?: ProjectSqlModels['relations'] }>(
      `/api/v1/pde/projects/${pid}/models`,
      { token: props.token }
    );
    sqlModels.value = { tables: data.tables || [], relations: data.relations || [] };
  } catch {
    sqlModels.value = undefined;
  }
});

const triplet = computed(() => buildPageNodeBundle(props.currentPage, props.allPages));
const modBundle = computed(() => generateModuleFolderBundles(props.allPages));
const projectBundle = computed(() =>
  // 005c: sqlModels 就绪时透传三参；缺省时保持 005b2 两参调用形态（两者输出一致）
  sqlModels.value
    ? generateProjectScaffoldBundle(props.allPages, props.projectDicts, sqlModels.value)
    : generateProjectScaffoldBundle(props.allPages, props.projectDicts)
);
const bePage = computed(() =>
  // 006c1: projectDicts 就绪时透传项目字典；缺省时保持 005c 契约调用形态（两者输出一致）
  props.projectDicts
    ? generateBackendPageFiles(props.currentPage, props.allPages, sqlModels.value, props.projectDicts)
    : generateBackendPageFiles(props.currentPage, props.allPages, sqlModels.value)
);
const allFiles = computed(() => ({
  ...projectBundle.value,
  ...Object.fromEntries(modBundle.value.nodes.flatMap((n) => Object.entries(n.files))),
  ...bePage.value.safeFiles,
  ...bePage.value.serviceStubs,
}));

const selectedPath = ref(triplet.value.vueFile);
const copied = ref(false);
const localTargetDir = ref('/Users/shenyang/Desktop/Ai study/biz-workbench/frontend');
const syncing = ref(false);
const syncReport = ref('');

const syncDirectlyToLocal = async () => {
  syncing.value = true;
  syncReport.value = '';
  try {
    const inc = sqlModels.value
      ? generateSafeIncrementalBundle(props.allPages, props.projectDicts, sqlModels.value)
      : generateSafeIncrementalBundle(props.allPages, props.projectDicts);
    const res = await fetch('/api/v1/pde/sync-to-local', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(props.token ? { Authorization: `Bearer ${props.token}` } : {}),
      },
      body: JSON.stringify({
        targetDir: localTargetDir.value,
        safeFiles: inc.safeFiles,
        logicStubs: inc.logicStubs,
        saveBackupZip: true,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data?.detail || `HTTP ${res.status}`);
    syncReport.value = `✅ 已更新 ${data.updatedCount} 个生成文件，初始化 ${data.createdLogicCount} 个新钩子，保护跳过 ${data.skippedLogicCount} 个本地 .logic.ts`;
  } catch (e: any) {
    syncReport.value = `❌ 同步失败：${e?.message || e}`;
  } finally {
    syncing.value = false;
  }
};

const pageFileItems = computed(() => {
  const items: Array<{ path: string; shortName: string; tag: string; tagClass: string }> = [];
  for (const n of modBundle.value.nodes) {
    const isCur = n.slug === triplet.value.slug;
    items.push(
      { path: n.vueFile, shortName: `${n.slug}/${n.slug}.generated.vue`, tag: isCur ? '当前' : '覆盖', tagClass: 'overwrite' },
      { path: n.logicFile, shortName: `${n.slug}/${n.slug}.logic.ts`, tag: '手写', tagClass: 'protect' },
      { path: n.schemaFile, shortName: `${n.slug}/${n.slug}.schema.json`, tag: '契约', tagClass: 'schema' }
    );
  }
  return items;
});

const runtimeFileItems = computed(() => [
  { path: bePage.value.frontendApiFile, shortName: `${bePage.value.slug}.api.ts (查看/新增/修改)`, tag: '接口', tagClass: 'schema' },
  { path: `backend/src/api/generated/${bePage.value.slug}_controller.py`, shortName: `${bePage.value.slug}_controller.py`, tag: '覆盖', tagClass: 'overwrite' },
  { path: `backend/src/services/generated/base_${bePage.value.slug}_service.py`, shortName: `base_${bePage.value.slug}_service.py`, tag: '覆盖', tagClass: 'overwrite' },
  { path: bePage.value.serviceStubPath, shortName: `${bePage.value.slug}_service.py`, tag: '手写', tagClass: 'protect' },
  { path: `backend/src/repositories/generated/${bePage.value.slug}_repo.py`, shortName: `${bePage.value.slug}_repo.py`, tag: '覆盖', tagClass: 'overwrite' },
  { path: `backend/src/schemas/generated/${bePage.value.slug}_schema.py`, shortName: `${bePage.value.slug}_schema.py`, tag: '覆盖', tagClass: 'overwrite' },
  { path: `backend/scripts/generated/${bePage.value.slug}.sql`, shortName: `${bePage.value.slug}.sql`, tag: 'DDL', tagClass: 'schema' },
  { path: 'sync_from_downloads.py', shortName: 'sync_from_downloads.py', tag: '同步', tagClass: 'fw' },
  { path: 'pde_sync.config.json', shortName: 'pde_sync.config.json', tag: '配置', tagClass: 'fw' },
  { path: 'src/pde-runtime/usePdePage.ts', shortName: 'usePdePage.ts', tag: '基建', tagClass: 'fw' },
  { path: 'src/pde-runtime/PdeSubpageModal.vue', shortName: 'PdeSubpageModal.vue', tag: '基建', tagClass: 'fw' },
  { path: 'src/pde-runtime/projectDicts.ts', shortName: 'projectDicts.ts', tag: '基建', tagClass: 'fw' },
]);

const copyCurrentCode = async () => {
  const txt = allFiles.value[selectedPath.value] || '';
  try {
    await navigator.clipboard.writeText(txt);
  } catch {
    const ta = document.createElement('textarea');
    ta.value = txt;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    document.body.removeChild(ta);
  }
  copied.value = true;
  setTimeout(() => { copied.value = false; }, 1800);
};

const downloadZip = async (mode: 'safe_incremental' | 'page' | 'project' | 'runtime_only') => {
  const filesToPack =
    mode === 'runtime_only'
      ? generateCoreRuntimeFiles(props.projectDicts)
      : mode === 'safe_incremental'
        ? generateSafeIncrementalBundle(props.allPages, props.projectDicts, sqlModels.value).allZipFiles
        : mode === 'page'
          ? triplet.value.files
          : projectBundle.value;

  const archiveName =
    mode === 'runtime_only'
      ? 'pde-runtime-core.zip'
      : mode === 'safe_incremental'
        ? 'biz-workbench-safe-sync.zip'
        : mode === 'page'
          ? `${triplet.value.slug}-triplet.zip`
          : 'biz-workbench-scaffold.zip';

  try {
    const res = await fetch('/api/v1/pde/export-frontend-zip', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(props.token ? { Authorization: `Bearer ${props.token}` } : {}),
      },
      body: JSON.stringify({ archiveName, files: filesToPack }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = archiveName;
    a.click();
    URL.revokeObjectURL(url);
  } catch {
    const blob = new Blob([allFiles.value[selectedPath.value] || ''], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = selectedPath.value.split('/').pop() || 'generated.vue';
    a.click();
    URL.revokeObjectURL(url);
  }
};
</script>

<style scoped>
.cg-mask { position: fixed; inset: 0; z-index: 110; background: rgba(15, 23, 42, 0.65); display: flex; align-items: center; justify-content: center; }
.cg-modal { width: 1180px; max-width: 95vw; height: 86vh; background: #fff; border-radius: 10px; overflow: hidden; display: flex; flex-direction: column; box-shadow: 0 24px 48px rgba(0, 0, 0, 0.32); }
.cg-head { display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; background: #0f172a; color: #fff; gap: 10px; flex-wrap: wrap; }
.cg-title { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.cg-title small { color: #94a3b8; font-size: 11px; }
.cg-badge { background: #38bdf8; color: #0f172a; font-weight: 700; font-size: 11px; padding: 2px 8px; border-radius: 999px; }
.cg-actions { display: flex; align-items: center; gap: 8px; }
.cg-btn { padding: 5px 10px; border: 1px solid #334155; background: #1e293b; color: #e2e8f0; border-radius: 6px; cursor: pointer; font-size: 12px; }
.cg-btn:hover { border-color: #38bdf8; color: #fff; }
.cg-btn.primary { background: #2563eb; border-color: #2563eb; color: #fff; font-weight: 600; }
.cg-close { border: none; background: transparent; color: #94a3b8; font-size: 16px; cursor: pointer; padding: 2px 6px; }
.local-sync-bar { display: flex; align-items: center; gap: 8px; padding: 8px 16px; background: #eff6ff; border-bottom: 1px solid #bfdbfe; font-size: 12px; flex-wrap: wrap; }
.ls-lbl { font-weight: 600; color: #1e40af; }
.ls-input { flex: 1; min-width: 280px; padding: 4px 8px; border: 1px solid #93c5fd; border-radius: 5px; font-size: 12px; font-family: monospace; }
.ls-btn { padding: 5px 12px; background: #10b981; color: #052e16; border: 1px solid #059669; border-radius: 6px; font-weight: 600; cursor: pointer; font-size: 12px; }
.ls-btn:disabled { opacity: 0.6; cursor: not-allowed; }
.ls-report { color: #0f172a; font-weight: 500; }
.cg-body { flex: 1; display: flex; overflow: hidden; }
.cg-tree { width: 260px; background: #f8fafc; border-right: 1px solid #e2e8f0; padding: 12px 8px; display: flex; flex-direction: column; gap: 4px; overflow-y: auto; }
.tree-sec-title { font-size: 11px; font-weight: 700; color: #64748b; padding: 0 6px 4px; }
.tree-item { display: flex; align-items: center; gap: 6px; padding: 7px 8px; border: 1px solid transparent; background: transparent; border-radius: 6px; cursor: pointer; text-align: left; font-size: 12px; color: #1e293b; }
.tree-item:hover { background: #eff6ff; }
.tree-item.active { background: #dbeafe; border-color: #93c5fd; font-weight: 600; color: #1d4ed8; }
.f-tag { font-size: 10px; padding: 1px 5px; border-radius: 4px; font-weight: 700; flex-shrink: 0; }
.f-tag.overwrite { background: #fef3c7; color: #92400e; }
.f-tag.protect { background: #dcfce7; color: #166534; }
.f-tag.schema { background: #e0e7ff; color: #3730a3; }
.f-tag.fw { background: #f1f5f9; color: #334155; border: 1px solid #cbd5e1; }
.f-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.cg-editor { flex: 1; display: flex; flex-direction: column; overflow: hidden; background: #0f172a; }
.ed-bar { display: flex; justify-content: space-between; align-items: center; padding: 8px 14px; background: #1e293b; color: #e2e8f0; font-size: 12px; border-bottom: 1px solid #334155; gap: 8px; }
.ed-ops { display: flex; align-items: center; gap: 10px; }
.safe-tip { color: #4ade80; font-size: 11px; }
.fw-tip { color: #38bdf8; font-size: 11px; }
.gen-tip { color: #fbbf24; font-size: 11px; }
.copy-code-btn { padding: 4px 10px; border: 1px solid #475569; background: #0f172a; color: #fff; border-radius: 5px; cursor: pointer; font-size: 11px; }
.code-view { flex: 1; margin: 0; padding: 14px 16px; overflow: auto; color: #e2e8f0; font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 12px; line-height: 1.55; }
</style>
