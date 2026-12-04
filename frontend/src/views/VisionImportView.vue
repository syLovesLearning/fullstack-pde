<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { apiUrl } from '../api/client'
import { listPdePages, listPdeProjects, savePdePage } from '../api/pdeClient'
import type { PdePageRecord, PdeProjectItem, PdeSchema } from '../types/pde'

const props = defineProps<{ token: string; role: string; activeProjectId: string }>()
const emit = defineEmits<{ openStudio: [payload: { projectId: string; pageId: string }] }>()

interface StepLog {
  stage: string
  message: string
  time: string
}

interface VisionHistoryItem {
  id: string
  createdAt: string
  projectId: string
  pageName: string
  status: 'running' | 'ok' | 'error'
  prompt: string
  summary: string
  errMsg: string
  steps: StepLog[]
  resultSchema: PdeSchema | null
  debugTrace: Record<string, unknown> | null
}

const HISTORY_KEY = 'pde_vision_history_v1'

const projects = ref<PdeProjectItem[]>([])
const targetProjectId = ref('')
const pages = ref<PdePageRecord[]>([])
const parentPageId = ref('')
const visionModel = ref('glm-5.4')
const VISION_MODELS = [
  { value: 'glm-5.4', label: 'GLM-5.4 (高精度)' },
  { value: 'glm-5.3-flash', label: 'GLM-5.3-Flash (极速)' },
  { value: 'glm-4v-plus', label: 'GLM-4V-Plus' },
  { value: 'glm-4v-flash', label: 'GLM-4V-Flash (免费)' },
]
const imgBase64 = ref('')
const promptText = ref('')
const loading = ref(false)
const errMsg = ref('')
const steps = ref<StepLog[]>([])
const streamedLines = ref<string[]>([])
const resultSchema = ref<PdeSchema | null>(null)
const selectedKeys = ref<Record<string, boolean>>({})
const importTargetPageId = ref('__new__')
const alsoBindBlocks = ref(true)

const selectedFieldCount = computed(() =>
  (resultSchema.value?.domainModel.entities[0]?.fields || []).filter((f) => selectedKeys.value[f.key]).length
)
function initSelectedKeys(schema: PdeSchema | null) {
  const map: Record<string, boolean> = {}
  for (const f of schema?.domainModel.entities[0]?.fields || []) map[f.key] = true
  selectedKeys.value = map
}
function toggleAllVisionFields(val: boolean) {
  for (const f of resultSchema.value?.domainModel.entities[0]?.fields || []) {
    selectedKeys.value[f.key] = val
  }
}
const resultSummary = ref('')
const debugTrace = ref<Record<string, unknown> | null>(null)
const copiedTrace = ref(false)
const saving = ref(false)
const historyList = ref<VisionHistoryItem[]>([])
const activeHistoryId = ref('')

function loadHistory() {
  try {
    const raw = localStorage.getItem(HISTORY_KEY)
    if (raw) historyList.value = JSON.parse(raw)
  } catch {
    historyList.value = []
  }
}

function saveHistory(list: VisionHistoryItem[]) {
  historyList.value = list.slice(0, 15)
  try {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(historyList.value))
  } catch {
    /* ignore quota errors */
  }
}

function upsertHistoryRecord(status: 'running' | 'ok' | 'error') {
  const id = activeHistoryId.value || `vh_${Date.now()}`
  activeHistoryId.value = id
  const item: VisionHistoryItem = {
    id,
    createdAt: new Date().toLocaleString(),
    projectId: targetProjectId.value,
    pageName: resultSchema.value?.meta.pageName || (status === 'running' ? '正在识图...' : status === 'error' ? '识图失败记录' : '识图记录'),
    status,
    prompt: promptText.value.trim(),
    summary: resultSummary.value,
    errMsg: errMsg.value,
    steps: JSON.parse(JSON.stringify(steps.value)),
    resultSchema: resultSchema.value ? JSON.parse(JSON.stringify(resultSchema.value)) : null,
    debugTrace: debugTrace.value ? JSON.parse(JSON.stringify(debugTrace.value)) : null,
  }
  const rest = historyList.value.filter((h) => h.id !== id)
  saveHistory([item, ...rest])
}

function restoreHistory(item: VisionHistoryItem) {
  activeHistoryId.value = item.id
  if (item.projectId) targetProjectId.value = item.projectId
  promptText.value = item.prompt
  steps.value = JSON.parse(JSON.stringify(item.steps || []))
  errMsg.value = item.errMsg || ''
  resultSummary.value = item.summary || ''
  resultSchema.value = item.resultSchema ? JSON.parse(JSON.stringify(item.resultSchema)) : null
  initSelectedKeys(resultSchema.value)
  debugTrace.value = item.debugTrace ? JSON.parse(JSON.stringify(item.debugTrace)) : null
}

function removeHistory(id: string) {
  saveHistory(historyList.value.filter((h) => h.id !== id))
  if (activeHistoryId.value === id) activeHistoryId.value = ''
}

function clearHistory() {
  saveHistory([])
  activeHistoryId.value = ''
}

async function loadProjects() {
  projects.value = await listPdeProjects(props.token)
  targetProjectId.value =
    projects.value.find((p) => p.id === props.activeProjectId)?.id || projects.value[0]?.id || ''
  if (targetProjectId.value) await loadPages()
}

async function loadPages() {
  if (!targetProjectId.value) return
  pages.value = await listPdePages(props.token, targetProjectId.value)
}

function readFile(file: File) {
  const reader = new FileReader()
  reader.onload = () => {
    imgBase64.value = String(reader.result || '')
  }
  reader.readAsDataURL(file)
}

function onFileChange(e: Event) {
  const f = (e.target as HTMLInputElement).files?.[0]
  if (f) readFile(f)
}

function onPaste(e: ClipboardEvent) {
  const items = e.clipboardData?.items || []
  for (const it of items) {
    if (it.type.startsWith('image/')) {
      const f = it.getAsFile()
      if (f) {
        readFile(f)
        break
      }
    }
  }
}

async function startRecognize() {
  if (!imgBase64.value || !targetProjectId.value || loading.value) return
  loading.value = true
  errMsg.value = ''
  steps.value = []
  streamedLines.value = []
  resultSchema.value = null
  resultSummary.value = ''
  debugTrace.value = null
  copiedTrace.value = false
  activeHistoryId.value = `vh_${Date.now()}`
  upsertHistoryRecord('running')

  try {
    const resp = await fetch(
      apiUrl(`/api/v1/pde/projects/${targetProjectId.value}/pages/from-image-stream`),
      {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${props.token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          image_base64: imgBase64.value,
          prompt: promptText.value.trim(),
          parent_page_id: parentPageId.value || null,
          vision_model: visionModel.value,
        }),
      },
    )
    if (!resp.ok || !resp.body) {
      throw new Error(`HTTP ${resp.status} ${resp.statusText}`)
    }

    const reader = resp.body.getReader()
    const decoder = new TextDecoder()
    let buf = ''
    let curEvent = 'message'

    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buf += decoder.decode(value, { stream: true })
      const lines = buf.split('\n')
      buf = lines.pop() || ''

      for (const raw of lines) {
        const line = raw.trimEnd()
        if (line.startsWith('event:')) {
          curEvent = line.slice(6).trim()
        } else if (line.startsWith('data:')) {
          const payload = JSON.parse(line.slice(5).trim())
          if (curEvent === 'stream_line') {
            streamedLines.value.push(payload.line)
          } else if (curEvent === 'step') {
            steps.value.push({
              stage: payload.stage,
              message: payload.message,
              time: new Date().toLocaleTimeString(),
            })
          } else if (curEvent === 'result') {
            resultSchema.value = payload.page_schema
            initSelectedKeys(payload.page_schema)
            resultSummary.value = payload.summary
          } else if (curEvent === 'debug') {
            debugTrace.value = payload
          } else if (curEvent === 'error') {
            errMsg.value = payload.detail || '识图失败'
          }
        }
      }
    }
  } catch (err) {
    errMsg.value = err instanceof Error ? err.message : String(err)
  } finally {
    loading.value = false
    upsertHistoryRecord(errMsg.value && !resultSchema.value ? 'error' : 'ok')
  }
}

async function saveAndOpen() {
  if (!resultSchema.value || !targetProjectId.value || props.role === 'readonly') return
  const chosenFields = (resultSchema.value.domainModel.entities[0]?.fields || []).filter((f) => selectedKeys.value[f.key])
  if (!chosenFields.length) {
    errMsg.value = '请至少勾选一个要加载的字段'
    return
  }
  const chosenSet = new Set(chosenFields.map((f) => f.key))
  saving.value = true
  try {
    if (importTargetPageId.value === '__new__') {
      const nextSchema = JSON.parse(JSON.stringify(resultSchema.value)) as PdeSchema
      nextSchema.domainModel.entities[0].fields = JSON.parse(JSON.stringify(chosenFields))
      for (const blk of nextSchema.blocks) {
        if (Array.isArray(blk.props?.formFields)) blk.props.formFields = blk.props.formFields.filter((k: string) => chosenSet.has(k))
        if (Array.isArray(blk.props?.columns)) blk.props.columns = blk.props.columns.filter((k: string) => chosenSet.has(k))
      }
      await savePdePage(props.token, targetProjectId.value, nextSchema, pages.value.length * 10)
      emit('openStudio', { projectId: targetProjectId.value, pageId: nextSchema.meta.pageId })
    } else {
      const rec = pages.value.find((p) => p.page_id === importTargetPageId.value)
      if (!rec) throw new Error('目标页面不存在')
      const targetSchema = JSON.parse(JSON.stringify(rec.schema_json)) as PdeSchema
      const ent = targetSchema.domainModel.entities[0]
      const existing = new Set(ent.fields.map((f) => f.key))
      const addedKeys: string[] = []
      for (const f of chosenFields) {
        if (!existing.has(f.key)) {
          ent.fields.push(JSON.parse(JSON.stringify(f)))
          existing.add(f.key)
        }
        addedKeys.push(f.key)
      }
      if (alsoBindBlocks.value) {
        for (const blk of targetSchema.blocks) {
          if (blk.type === 'DataTable') blk.props.columns = Array.from(new Set([...(blk.props.columns || []), ...addedKeys]))
          if (blk.type === 'FormSection') blk.props.formFields = Array.from(new Set([...(blk.props.formFields || []), ...addedKeys]))
        }
      }
      await savePdePage(props.token, targetProjectId.value, targetSchema, rec.sort_order)
      emit('openStudio', { projectId: targetProjectId.value, pageId: targetSchema.meta.pageId })
    }
  } catch (err) {
    errMsg.value = err instanceof Error ? err.message : '保存失败'
  } finally {
    saving.value = false
  }
}

function copyDebugTrace() {
  if (!debugTrace.value) return
  navigator.clipboard.writeText(JSON.stringify(debugTrace.value, null, 2))
  copiedTrace.value = true
  setTimeout(() => { copiedTrace.value = false }, 2000)
}

onMounted(() => { loadHistory(); void loadProjects() })
</script>

<template>
  <div class="vision-page" @paste="onPaste">
    <div class="page-head">
      <div>
        <h2>📷 识图建页工作台</h2>
        <p class="sub">上传或 Ctrl/Cmd+V 粘贴页面截图，实时追踪多模态识别过程，输出「表单 / 表格」两类标准结构与自定义组件开发说明。</p>
      </div>
    </div>

    <div class="split-grid">
      <div class="left-stack">
      <section class="card left-col">
        <div class="form-row">
          <label>目标项目</label>
          <select v-model="targetProjectId" class="inp" @change="loadPages">
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </div>
        <div class="form-row">
          <label>视觉识别模型（支持切换额度模型）</label>
          <select v-model="visionModel" class="inp">
            <option v-for="m in VISION_MODELS" :key="m.value" :value="m.value">{{ m.label }}</option>
          </select>
        </div>
        <div class="form-row">
          <label>挂载父页面（可选，留空则为顶级主页面）</label>
          <select v-model="parentPageId" class="inp">
            <option value="">不挂载（作为顶级主入口页面）</option>
            <option v-for="pg in pages" :key="pg.page_id" :value="pg.page_id">{{ pg.page_name }}</option>
          </select>
        </div>
        <div class="form-row">
          <label>上传或粘贴界面截图（在此页面直接按 Ctrl+V / Cmd+V）</label>
          <input type="file" accept="image/*" @change="onFileChange" />
          <div v-if="imgBase64" class="preview-box">
            <img :src="imgBase64" alt="截图预览" />
          </div>
          <div v-else class="drop-tip">暂无图片：请上方选择文件，或直接 Ctrl+V / Cmd+V 粘贴截图</div>
        </div>
        <div class="form-row">
          <label>补充识别要求（可选）</label>
          <input v-model="promptText" class="inp" placeholder="如：顶部是三列表单，底部是供应商明细表，选择按钮标为自定义组件" />
        </div>
        <button class="btn btn-primary" :disabled="!imgBase64 || loading || role === 'readonly'" @click="startRecognize">
          {{ loading ? '正在流式识别中...' : '开始 AI 识图识别' }}
        </button>
      </section>

      <section class="card history-card">
        <div class="hist-head">
          <strong>📜 历史识图记录 ({{ historyList.length }})</strong>
          <button v-if="historyList.length" class="mini-clr" @click="clearHistory">清空</button>
        </div>
        <div v-if="!historyList.length" class="empty-tip">暂无历史识图记录（切换页面后仍会保留）</div>
        <div class="hist-list">
          <div
            v-for="h in historyList"
            :key="h.id"
            class="hist-item"
            :class="{ active: h.id === activeHistoryId, err: h.status === 'error' }"
            @click="restoreHistory(h)"
          >
            <div class="hist-top">
              <span class="hist-name">{{ h.status === 'ok' ? '✓' : h.status === 'running' ? '⏳' : '✕' }} {{ h.pageName }}</span>
              <button class="hist-del" @click.stop="removeHistory(h.id)">✕</button>
            </div>
            <div class="hist-time">{{ h.createdAt }}</div>
          </div>
        </div>
      </section>
      </div>

      <section class="card right-col">
        <div class="panel-title">识别过程追踪与结果预览</div>

        <div class="timeline">
          <div v-if="!steps.length && !errMsg" class="empty-tip">点击左侧「开始 AI 识图识别」后，此处将实时展示识别步骤...</div>
          <div v-for="(st, idx) in steps" :key="idx" class="step-item">
            <span class="step-dot">✓</span>
            <div class="step-body">
              <div class="step-msg">{{ st.message }}</div>
              <div class="step-time">{{ st.time }}</div>
            </div>
          </div>
          <div v-if="streamedLines.length" class="stream-preview">
            <div class="stream-title">实时流式识别中（已收到 {{ streamedLines.length }} 条）：</div>
            <div v-for="(sl, sIdx) in streamedLines.slice(-6)" :key="sIdx" class="stream-line">{{ sl }}</div>
          </div>
          <div v-if="loading" class="step-item running">
            <span class="step-dot">⏳</span>
            <div class="step-msg">等待模型输出中...</div>
          </div>
        </div>

        <div v-if="errMsg" class="err-box">{{ errMsg }}</div>

        <details v-if="debugTrace" class="trace-box" :open="Boolean(errMsg)">
          <summary class="trace-head">
            <span>🔍 全链路调试数据（请求参数 / 模型原始返回 / 报错堆栈）</span>
            <button type="button" class="copy-trace-btn" @click.stop="copyDebugTrace">
              {{ copiedTrace ? '✓ 已复制' : '📋 一键复制完整链路' }}
            </button>
          </summary>
          <pre class="trace-pre">{{ JSON.stringify(debugTrace, null, 2) }}</pre>
        </details>

        <div v-if="resultSchema" class="result-box">
          <div class="res-head">
            <div>
              <strong>{{ resultSchema.meta.pageName }}</strong>
              <span class="badge badge-blue">{{ resultSchema.meta.pageKind }}</span>
              <p class="res-sum">{{ resultSummary }}（已选 {{ selectedFieldCount }} 个字段）</p>
            </div>
            <div class="import-ops">
              <select v-model="importTargetPageId" class="inp">
                <option value="__new__">+ 新建独立页面</option>
                <option v-for="pg in pages" :key="pg.page_id" :value="pg.page_id">加载到页面契约: {{ pg.page_name }}</option>
              </select>
              <label v-if="importTargetPageId !== '__new__'" class="chk-bind">
                <input v-model="alsoBindBlocks" type="checkbox" />同时绑定到表格/表单
              </label>
              <button class="btn btn-primary" :disabled="saving || !selectedFieldCount" @click="saveAndOpen">
                {{ saving ? '保存中...' : '按所选字段加载并进入工作台 ↗' }}
              </button>
            </div>
          </div>

          <div class="blk-pills">
            <span v-for="b in resultSchema.blocks" :key="b.id" class="blk-pill">
              [{{ b.type }}] {{ b.title }}
            </span>
          </div>

          <div class="tbl-wrap">
            <table class="spec-tbl">
              <thead>
                <tr><th><input type="checkbox" :checked="selectedFieldCount === (resultSchema.domainModel.entities[0]?.fields.length || 0)" @change="toggleAllVisionFields(($event.target as HTMLInputElement).checked)" /></th><th>中文名</th><th>Key</th><th>组件类型</th><th>必填</th><th>自定义开发说明</th></tr>
              </thead>
              <tbody>
                <tr v-for="f in resultSchema.domainModel.entities[0]?.fields || []" :key="f.key">
                  <td><input v-model="selectedKeys[f.key]" type="checkbox" /></td>
                  <td><strong>{{ f.label }}</strong></td>
                  <td><code>{{ f.key }}</code></td>
                  <td>
                    <span class="comp-tag" :class="{ custom: f.uiComponent === 'custom' }">
                      {{ f.uiComponent || 'input' }}
                    </span>
                  </td>
                  <td>{{ f.required ? '是' : '否' }}</td>
                  <td class="note-cell">{{ f.customNote || f.interaction || '-' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.vision-page { display: flex; flex-direction: column; gap: 16px; }
.page-head h2 { margin: 0; font-size: 18px; }
.sub { margin: 4px 0 0; font-size: 13px; color: var(--muted); }
.split-grid { display: grid; grid-template-columns: 420px 1fr; gap: 16px; align-items: start; }
.card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; display: flex; flex-direction: column; gap: 12px; }
.form-row { display: flex; flex-direction: column; gap: 6px; font-size: 12px; }
.form-row label { font-weight: 600; color: #334155; }
.inp { padding: 7px 10px; border: 1px solid var(--border); border-radius: 8px; font-size: 13px; }
.preview-box { max-height: 240px; overflow: auto; border: 1px solid var(--border); border-radius: 8px; padding: 4px; background: #f8fafc; }
.preview-box img { width: 100%; display: block; border-radius: 6px; }
.drop-tip { padding: 28px 12px; border: 1px dashed #94a3b8; border-radius: 8px; text-align: center; color: #64748b; font-size: 12px; background: #f8fafc; }
.panel-title { font-weight: 700; font-size: 14px; border-bottom: 1px solid var(--border); padding-bottom: 8px; }
.timeline { display: flex; flex-direction: column; gap: 8px; background: #f8fafc; padding: 12px; border-radius: 8px; border: 1px solid #e2e8f0; }
.empty-tip { font-size: 12px; color: #94a3b8; text-align: center; padding: 10px; }
.step-item { display: flex; gap: 8px; align-items: flex-start; font-size: 12px; }
.step-dot { width: 18px; height: 18px; border-radius: 50%; background: #dcfce7; color: #16a34a; display: inline-flex; align-items: center; justify-content: center; font-size: 11px; flex-shrink: 0; }
.step-item.running .step-dot { background: #fef3c7; color: #d97706; }
.step-msg { color: #0f172a; font-weight: 500; }
.step-time { font-size: 10px; color: #64748b; }
.stream-preview { background: #fff; border: 1px dashed #93c5fd; border-radius: 6px; padding: 8px; display: flex; flex-direction: column; gap: 3px; font-size: 11px; }
.stream-title { font-weight: 600; color: #2563eb; }
.stream-line { font-family: monospace; color: #334155; }
.err-box { background: var(--err-soft); color: var(--err); padding: 10px 12px; border-radius: 8px; font-size: 12px; }
.result-box { display: flex; flex-direction: column; gap: 10px; }
.res-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
.res-sum { margin: 4px 0 0; font-size: 12px; color: #475569; }
.blk-pills { display: flex; gap: 6px; flex-wrap: wrap; }
.blk-pill { background: #eff6ff; color: #1d4ed8; border: 1px solid #bfdbfe; padding: 2px 8px; border-radius: 6px; font-size: 12px; font-weight: 600; }
.tbl-wrap { max-height: 320px; overflow: auto; border: 1px solid #e2e8f0; border-radius: 8px; }
.spec-tbl { width: 100%; border-collapse: collapse; font-size: 12px; }
.spec-tbl th, .spec-tbl td { border-bottom: 1px solid #e2e8f0; padding: 6px 8px; text-align: left; }
.spec-tbl th { background: #f1f5f9; position: sticky; top: 0; }
.comp-tag { padding: 1px 6px; border-radius: 4px; background: #f1f5f9; color: #334155; font-size: 11px; }
.comp-tag.custom { background: #fef3c7; color: #b45309; font-weight: 600; }
.note-cell { color: #475569; max-width: 260px; }
.import-ops { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.chk-bind { display: flex; align-items: center; gap: 4px; font-size: 12px; color: #334155; }
.left-stack { display: flex; flex-direction: column; gap: 14px; }
.hist-head { display: flex; justify-content: space-between; align-items: center; font-size: 13px; }
.mini-clr { border: 1px solid #cbd5e1; background: #fff; color: #64748b; border-radius: 4px; padding: 2px 8px; font-size: 11px; cursor: pointer; }
.hist-list { display: flex; flex-direction: column; gap: 6px; max-height: 240px; overflow-y: auto; }
.hist-item { padding: 8px 10px; border: 1px solid #e2e8f0; border-radius: 6px; cursor: pointer; background: #f8fafc; }
.hist-item.active { border-color: #2563eb; background: #eff6ff; }
.hist-item.err { border-color: #fecaca; background: #fef2f2; }
.hist-top { display: flex; justify-content: space-between; align-items: center; font-size: 12px; font-weight: 600; }
.hist-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.hist-del { border: none; background: transparent; color: #94a3b8; cursor: pointer; font-size: 11px; }
.hist-time { font-size: 10px; color: #64748b; margin-top: 2px; }
.trace-box { border: 1px solid #cbd5e1; border-radius: 8px; background: #f8fafc; padding: 8px 10px; font-size: 12px; }
.trace-head { display: flex; justify-content: space-between; align-items: center; cursor: pointer; font-weight: 600; color: #334155; gap: 8px; }
.copy-trace-btn { padding: 3px 8px; border: 1px solid #cbd5e1; background: #fff; border-radius: 4px; cursor: pointer; font-size: 11px; color: #2563eb; }
.trace-pre { margin: 8px 0 0; background: #0f172a; color: #e2e8f0; padding: 10px; border-radius: 6px; font-size: 11px; max-height: 280px; overflow: auto; white-space: pre-wrap; word-break: break-all; }
</style>
