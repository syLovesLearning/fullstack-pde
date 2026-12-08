<template>
  <div class="panel-card">
    <div class="panel-title">页面与版本配置</div>
    <div class="field-row"><label>页面名称</label><input v-model="schema.meta.pageName" /></div>
    <div class="field-row">
      <label>所属父页面（把当前页设为另一个页面的子页面）</label>
      <select :value="schema.meta.parentPageId || ''" @change="onParentChange">
        <option value="">无（作为顶级主入口页面）</option>
        <option v-for="cand in parentCandidates" :key="cand.meta.pageId" :value="cand.meta.pageId">
          {{ cand.meta.pageName }} ({{ cand.meta.routePath }})
        </option>
      </select>
    </div>
    <div v-if="schema.meta.pageKind !== 'flow'" class="field-row">
      <label>绑定审批流</label>
      <select :value="schema.meta.boundWorkflowPageId || ''" @change="onBoundWorkflowChange">
        <option value="">未绑定（无审批状态联动）</option>
        <option v-for="fp in flowPages" :key="fp.meta.pageId" :value="fp.meta.pageId">
          {{ fp.meta.pageName }} ({{ fp.meta.pageId }})
        </option>
      </select>
    </div>
    <div class="grid-2">
      <div class="field-row"><label>路由路径</label><input v-model="schema.meta.routePath" /></div>
      <div class="field-row"><label>版本号</label><input v-model="schema.meta.version" /></div>
    </div>
    <div class="field-row"><label>PRD 概述</label><textarea v-model="schema.meta.prdSummary" rows="3"></textarea></div>
    <div v-if="schema.meta.pageKind === 'screen'" class="field-row">
      <label>大屏主题</label>
      <select v-model="schema.screenView.canvas.theme"><option value="dark-tech">深空科技蓝</option><option value="light-clean">浅色极简</option></select>
    </div>
    <button class="bump-btn" @click="bumpVersion">递增版本 (+0.0.1)</button>
    <button
      v-if="schema.meta.pageKind !== 'flow'"
      class="bump-btn sync-btn"
      :disabled="!schema.meta.boundWorkflowPageId"
      @click="onSyncStatus"
    >⚡ 一键推导状态字典</button>
    <p v-if="schema.meta.pageKind !== 'flow' && !schema.meta.boundWorkflowPageId" class="workflow-hint">
      请先在页面树新建并绑定审批流页面，方可使用状态字典推导
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { PdeSchema } from '../../types/pde';

const props = defineProps<{ schema: PdeSchema; pages?: PdeSchema[]; role?: string }>();
const emit = defineEmits<{ 'sync-workflow-status': [] }>();

const parentCandidates = computed(() => {
  const all = props.pages || [];
  const selfId = props.schema.meta.pageId;
  // 排除自身及其后代页面，防止循环挂载
  const descendants = new Set<string>([selfId]);
  let changed = true;
  while (changed) {
    changed = false;
    for (const p of all) {
      if (p.meta.parentPageId && descendants.has(p.meta.parentPageId) && !descendants.has(p.meta.pageId)) {
        descendants.add(p.meta.pageId);
        changed = true;
      }
    }
  }
  return all.filter((p) => !descendants.has(p.meta.pageId));
});

const onParentChange = (e: Event) => {
  const val = (e.target as HTMLSelectElement).value;
  if (val) {
    props.schema.meta.parentPageId = val;
  } else {
    delete props.schema.meta.parentPageId;
  }
};

const flowPages = computed(() => (props.pages || []).filter((p) => p.meta.pageKind === 'flow'));

const onBoundWorkflowChange = (e: Event) => {
  const val = (e.target as HTMLSelectElement).value;
  if (val) {
    props.schema.meta.boundWorkflowPageId = val;
  } else {
    delete props.schema.meta.boundWorkflowPageId;
  }
};

// 未绑定审批流时按钮置灰引导；仅可写角色可触发状态字典推导
const onSyncStatus = () => { if (props.role !== 'readonly') emit('sync-workflow-status'); };

const bumpVersion = () => {
  const parts = props.schema.meta.version.split('.').map(Number);
  if (parts.length === 3 && !parts.some(isNaN)) { parts[2] += 1; props.schema.meta.version = parts.join('.'); }
};
</script>

<style scoped>
.panel-card { display: flex; flex-direction: column; gap: 8px; font-size: 12px; }
.panel-title { font-weight: 700; color: #1e293b; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; }
.field-row { display: flex; flex-direction: column; gap: 4px; }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
input, select, textarea { width: 100%; padding: 5px 8px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 12px; font-family: inherit; }
.bump-btn { padding: 6px; background: #0f172a; color: #fff; border: none; border-radius: 4px; cursor: pointer; }
.sync-btn { background: #2563eb; }
.bump-btn:disabled { opacity: 0.55; cursor: not-allowed; }
.workflow-hint { margin: 0; font-size: 11px; color: #94a3b8; line-height: 1.4; }
</style>
