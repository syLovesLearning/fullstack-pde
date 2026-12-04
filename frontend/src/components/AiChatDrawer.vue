<template>
  <div class="ai-chat-bar">
    <div v-if="logs.length" class="chat-history">
      <div v-for="(item, i) in logs" :key="i" class="chat-msg" :class="item.role">
        <div class="msg-row">
          <div class="msg-main">
            <strong>{{ item.role === 'user' ? '你' : item.role === 'error' ? '沙箱拦截' : 'AI 助手' }}：</strong>
            <span class="msg-text">{{ item.text }}</span>
            <span v-if="item.source" class="src-tag">{{ item.source === 'llm' ? 'LLM' : '规则兜底' }}</span>
          </div>
          <div class="msg-ops">
            <button
              v-if="item.changes?.length || item.ops?.length"
              class="detail-btn"
              @click="toggleDetail(i)"
            >
              {{ expanded[i] ? '收起明细' : '查看改动' }}
            </button>
            <button
              v-if="hasHighlights && !item.undone && !item.confirmed"
              class="confirm-btn"
              @click="$emit('confirm-highlights', i)"
            >
              ✓ 确认改动
            </button>
            <span v-else-if="item.confirmed" class="confirmed-tag">已确认</span>
            <button
              v-if="item.snapshotVersionId && !item.undone"
              class="undo-btn"
              @click="$emit('undo', i, item.snapshotVersionId)"
            >
              撤销此次修改
            </button>
            <span v-else-if="item.undone" class="undone-tag">已撤销</span>
          </div>
        </div>
        <div v-if="expanded[i]" class="diff-box">
          <div v-for="(c, idx) in item.changes" :key="idx" class="diff-line">{{ c }}</div>
          <pre v-if="item.ops?.length" class="patch-code">{{ JSON.stringify(item.ops, null, 2) }}</pre>
        </div>
      </div>
    </div>

    <div v-if="attachedRefs.length" class="ref-bar">
      <span class="ref-label">已附带 JSON 段落：</span>
      <span v-for="r in attachedRefs" :key="r.id" class="ref-chip">
        📌 {{ r.title }} ({{ r.id }})
        <button class="ref-del" @click="removeRef(r.id)">✕</button>
      </span>
    </div>

    <div class="chat-input-row">
      <textarea
        ref="inputRef"
        v-model="prompt"
        rows="1"
        :disabled="loading"
        placeholder="点卡片「引用」自动插入标识并附带 JSON（Enter 发送，Shift+Enter 换行）..."
        @input="autoResize"
        @keydown="handleKeydown"
      ></textarea>
      <button class="send-btn" :disabled="loading || !prompt.trim()" @click="send">
        {{ loading ? '执行中...' : '发送修改' }}
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { nextTick, reactive, ref } from 'vue'

export interface AiChatLogItem {
  role: 'user' | 'ai' | 'error'
  text: string
  source?: 'llm' | 'fallback'
  changes?: string[]
  ops?: unknown[]
  snapshotVersionId?: string
  undone?: boolean
  confirmed?: boolean
}

export interface CitedSnippet {
  id: string
  title: string
  snippet: unknown
}

const props = defineProps<{ logs: AiChatLogItem[]; loading?: boolean; hasHighlights?: boolean }>()
const emit = defineEmits<{
  (e: 'submit-prompt', payload: { text: string; focusedSnippets: unknown[] }): void
  (e: 'undo', index: number, versionId: string): void
  (e: 'confirm-highlights', index: number): void
}>()

const prompt = ref('')
const inputRef = ref<HTMLTextAreaElement | null>(null)
const expanded = reactive<Record<number, boolean>>({})
const attachedRefs = ref<CitedSnippet[]>([])

const toggleDetail = (idx: number) => {
  expanded[idx] = !expanded[idx]
}

const removeRef = (id: string) => {
  attachedRefs.value = attachedRefs.value.filter((r) => r.id !== id)
}

const insertCitation = (item: CitedSnippet) => {
  const token = `@[${item.title}#${item.id}]`
  navigator.clipboard?.writeText(token).catch(() => {})
  if (!attachedRefs.value.some((r) => r.id === item.id)) {
    attachedRefs.value.push(item)
  }
  const sep = prompt.value && !prompt.value.endsWith(' ') && !prompt.value.endsWith('\n') ? ' ' : ''
  prompt.value = `${prompt.value}${sep}${token} `
  void nextTick(() => {
    autoResize()
    inputRef.value?.focus()
  })
}

defineExpose({ insertCitation })

const autoResize = () => {
  const el = inputRef.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = `${Math.min(el.scrollHeight, 108)}px`
}

const handleKeydown = (e: KeyboardEvent) => {
  if (e.key !== 'Enter') return
  if (e.shiftKey || e.isComposing) return
  e.preventDefault()
  send()
}

const send = () => {
  if (props.loading || !prompt.value.trim()) return
  emit('submit-prompt', {
    text: prompt.value.trim(),
    focusedSnippets: attachedRefs.value.map((r) => r.snippet),
  })
  prompt.value = ''
  attachedRefs.value = []
  void nextTick(autoResize)
}
</script>

<style scoped>
.ai-chat-bar { border-top: 1px solid #e2e8f0; background: #fff; padding: 8px 14px; display: flex; flex-direction: column; gap: 6px; }
.chat-history { max-height: 170px; overflow: auto; display: flex; flex-direction: column; gap: 4px; font-size: 12px; }
.chat-msg { padding: 5px 8px; border-radius: 4px; background: #f8fafc; display: flex; flex-direction: column; gap: 6px; }
.msg-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.chat-msg.user { background: #eff6ff; color: #1e3a8a; }
.chat-msg.ai { background: #f0fdf4; color: #166534; }
.chat-msg.error { background: #fef2f2; color: #b91c1c; }
.msg-main { display: flex; align-items: center; flex-wrap: wrap; gap: 4px; }
.msg-text { white-space: pre-wrap; }
.msg-ops { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
.src-tag { font-size: 10px; padding: 1px 5px; border-radius: 999px; background: rgba(15, 23, 42, 0.08); color: #334155; }
.detail-btn, .undo-btn { padding: 2px 8px; border: 1px solid #cbd5e1; background: #fff; border-radius: 4px; cursor: pointer; font-size: 11px; color: #0f172a; }
.confirm-btn { padding: 2px 8px; border: 1px solid #f59e0b; background: #fef3c7; color: #b45309; border-radius: 4px; cursor: pointer; font-size: 11px; font-weight: 600; }
.confirm-btn:hover { background: #fde68a; }
.confirmed-tag { font-size: 11px; color: #16a34a; }
.detail-btn:hover, .undo-btn:hover { background: #f1f5f9; }
.undone-tag { font-size: 11px; color: #64748b; }
.diff-box { background: #fff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px; color: #0f172a; display: flex; flex-direction: column; gap: 4px; }
.diff-line { font-size: 11px; color: #1e293b; }
.patch-code { margin: 4px 0 0; padding: 6px 8px; background: #0f172a; color: #e2e8f0; border-radius: 4px; font-size: 11px; overflow-x: auto; }
.ref-bar { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; font-size: 11px; }
.ref-label { color: #64748b; }
.ref-chip { display: inline-flex; align-items: center; gap: 4px; padding: 2px 8px; background: #eff6ff; color: #1d4ed8; border: 1px solid #bfdbfe; border-radius: 999px; }
.ref-del { border: none; background: transparent; color: #64748b; cursor: pointer; font-size: 11px; padding: 0 2px; }
.chat-input-row { display: flex; gap: 8px; align-items: flex-end; }
.chat-input-row textarea { flex: 1; padding: 7px 10px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; line-height: 1.45; resize: none; font-family: inherit; max-height: 108px; overflow-y: auto; }
.send-btn { padding: 7px 14px; background: #2563eb; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-size: 12px; flex-shrink: 0; }
.send-btn:disabled { opacity: 0.55; cursor: not-allowed; }
</style>
