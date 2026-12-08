<template>
  <div class="planner-mask" @click.self="emit('close')">
    <div class="planner-box">
      <header class="planner-head">
        <strong>✨ AI 建模块（一句话生成完整业务模块）</strong>
        <button class="x-btn" @click="emit('close')">✕</button>
      </header>
      <p class="hint">示例提示词：新建供应商准入模块：含台账列表、准入申请表、资质明细子表与分级审批流</p>
      <textarea v-model="prompt" rows="3" :disabled="planning" placeholder="一句话描述业务模块需求..."></textarea>
      <div class="plan-row">
        <button class="go-btn" :disabled="planning || !prompt.trim()" @click="onStartPlan">
          {{ planning ? '规划中...' : '开始规划' }}
        </button>
        <span v-if="planning" class="elapsed-tag">已用时 {{ elapsedSec }}s</span>
        <button v-if="planning" class="cancel-btn" @click="cancelPlan">取消生成</button>
        <ul v-if="steps.length" class="step-list">
          <li v-for="(s, i) in steps" :key="i">{{ s }}</li>
        </ul>
      </div>
      <p v-if="error" class="err">{{ error }}</p>
      <div v-if="bundle" class="plan-grid">
        <section class="plan-col">
          <h4>① SQL 表与关系（{{ bundle.tables.length }} 表 / {{ bundle.relations.length }} 关系）</h4>
          <label v-for="(t, i) in bundle.tables" :key="t.table_name" class="chk">
            <input v-model="tableSel[i]" type="checkbox" />
            <span>{{ t.table_title || t.table_name }}（{{ t.columns?.length || 0 }} 字段）</span>
          </label>
        </section>
        <section class="plan-col">
          <h4>② 项目字典（{{ bundle.dicts.length }}）</h4>
          <label v-for="(d, i) in bundle.dicts" :key="d.dict_code" class="chk">
            <input v-model="dictSel[i]" type="checkbox" />
            <span>{{ d.dict_name }}（{{ d.dict_code }}）</span>
          </label>
        </section>
        <section class="plan-col">
          <h4>③ 页面树（{{ bundle.pages.length }}）</h4>
          <label v-for="(p, i) in bundle.pages" :key="p.meta.pageId" class="chk">
            <input v-model="pageSel[i]" type="checkbox" />
            <span>{{ p.meta.pageName }}（{{ p.meta.pageKind }}）</span>
          </label>
        </section>
      </div>
      <footer v-if="bundle" class="planner-foot">
        <span class="src-tag">{{ bundle.source === 'llm' ? 'LLM 规划' : '离线兜底规划' }}：{{ bundle.module_name }}</span>
        <button v-if="role !== 'readonly'" class="ok-btn" :disabled="committing" @click="commitPlan">
          {{ committing ? '落库中...' : '确认落库' }}
        </button>
        <span v-else class="hint">只读角色不可落库</span>
      </footer>
    </div>
  </div>
</template>
<script setup lang="ts">
import { ref, watch } from 'vue'
import { apiRequest } from '../api/client'
import { savePdePage } from '../api/pdeClient'
import { upsertProjectDict, type ProjectDictOption } from '../api/pdeDictClient'
import { useAiPlanStream, type PlanBundle, type PlanTable, type PlanRelation } from '../composables/useAiPlanStream'
import type { PdeSchema } from '../types/pde'

const props = defineProps<{ token: string; projectId: string; role: string }>()
const emit = defineEmits<{ close: []; committed: [payload: { firstPageId?: string }] }>()

const prompt = ref('')
const committing = ref(false)
const tableSel = ref<boolean[]>([])
const dictSel = ref<boolean[]>([])
const pageSel = ref<boolean[]>([])
// SSE 消费契约（009a2）：POST ai-plan-module 流式读取（getReader 分块解析 SSE event: step/result）
// 已按 010c 契约下沉封装至 useAiPlanStream，弹窗仅复用其 planning/elapsedSec/steps/bundle/cancelPlan 状态
const { planning, elapsedSec, error, steps, bundle, startPlan: runPlan, cancelPlan } = useAiPlanStream()

watch(bundle, (b) => {
  if (!b) return
  tableSel.value = b.tables.map(() => true)
  dictSel.value = b.dicts.map(() => true)
  pageSel.value = b.pages.map(() => true)
})

const onStartPlan = () => {
  const text = prompt.value.trim()
  if (text && !planning.value) void runPlan(text, props.token, props.projectId)
}

// 确认落库：表模型先 GET 读回再增量合并（红线：绝不覆盖清空项目已有 SQL 表），字典逐条 upsert，页面逐张保存
async function commitPlan() {
  if (props.role === 'readonly' || !bundle.value || committing.value) return
  committing.value = true
  error.value = ''
  let firstPageId: string | undefined
  try {
    const tables = bundle.value.tables.filter((_, i) => tableSel.value[i])
    if (tables.length) {
      const existing = await apiRequest<{ tables?: PlanTable[]; relations?: PlanRelation[] }>(
        `/api/v1/pde/projects/${props.projectId}/models`, { token: props.token })
      const picked = new Set(tables.map((t) => t.table_name))
      const rels = bundle.value.relations.filter((r) => picked.has(r.source_table) && picked.has(r.target_table))
      const relIds = new Set(rels.map((r) => r.id))
      const mergedTables = [...(existing.tables || []).filter((t) => !picked.has(t.table_name)), ...tables]
      const mergedRels = [...(existing.relations || []).filter((r) => !relIds.has(r.id)), ...rels]
      await apiRequest(`/api/v1/pde/projects/${props.projectId}/models`, {
        method: 'PUT', token: props.token, body: { tables: mergedTables, relations: mergedRels },
      })
    }
    for (const d of bundle.value.dicts.filter((_, i) => dictSel.value[i])) {
      await upsertProjectDict(props.token, props.projectId, d.dict_code, {
        dict_name: d.dict_name, description: d.description || '',
        options: (d.options || []) as ProjectDictOption[],
      })
    }
    const pages = bundle.value.pages.filter((_, i) => pageSel.value[i])
    for (let i = 0; i < pages.length; i++) {
      const page = pages[i] as unknown as PdeSchema
      await savePdePage(props.token, props.projectId, page, i * 10)
      if (!firstPageId) firstPageId = page.meta.pageId
    }
    emit('committed', { firstPageId })
    emit('close')
  } catch (err) {
    error.value = err instanceof Error ? err.message : String(err)
  } finally {
    committing.value = false
  }
}
</script>

<style scoped>
.planner-mask { position: fixed; inset: 0; background: rgba(15, 23, 42, 0.45); display: flex; align-items: center; justify-content: center; z-index: 1500; }
.planner-box { width: min(880px, 94vw); max-height: 88vh; overflow: auto; background: #fff; border-radius: 12px; padding: 16px 18px; display: flex; flex-direction: column; gap: 10px; box-shadow: 0 18px 48px rgba(15, 23, 42, 0.3); }
.planner-head { display: flex; justify-content: space-between; align-items: center; }
.x-btn { border: none; background: transparent; cursor: pointer; font-size: 14px; color: #64748b; }
.hint { margin: 0; font-size: 12px; color: #64748b; }
textarea { width: 100%; box-sizing: border-box; font-size: 13px; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px; }
.plan-row { display: flex; gap: 10px; align-items: flex-start; }
.go-btn { padding: 6px 14px; background: #7c3aed; color: #fff; border: none; border-radius: 6px; cursor: pointer; flex-shrink: 0; }
.go-btn:disabled, .ok-btn:disabled { opacity: 0.6; cursor: not-allowed; }
.elapsed-tag { font-size: 12px; color: #64748b; flex-shrink: 0; white-space: nowrap; padding-top: 7px; }
.cancel-btn { padding: 6px 12px; background: #fff; color: #dc2626; border: 1px solid #dc2626; border-radius: 6px; cursor: pointer; flex-shrink: 0; }
.cancel-btn:hover { background: #fef2f2; }
.step-list { margin: 0; padding: 0; list-style: none; font-size: 12px; color: #2563eb; display: flex; flex-direction: column; gap: 2px; }
.err { margin: 0; color: #dc2626; font-size: 12px; }
.plan-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.plan-col { border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px; font-size: 12px; }
.plan-col h4 { margin: 0 0 8px; font-size: 12px; color: #0f172a; }
.chk { display: flex; align-items: center; gap: 6px; padding: 3px 0; cursor: pointer; }
.planner-foot { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
.src-tag { font-size: 12px; color: #64748b; }
.ok-btn { padding: 7px 16px; background: #2563eb; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-weight: 600; }
</style>
