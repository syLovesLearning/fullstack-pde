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
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { PdeSchema } from '../../types/pde';

const props = defineProps<{ schema: PdeSchema; pages?: PdeSchema[] }>();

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
</style>
