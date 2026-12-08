// useAiPlanStream — 「✨ AI 建模块」SSE 流式规划状态封装（010c）：秒级计时、取消中断与卸载清理。
import { onBeforeUnmount, ref } from 'vue'
import { apiUrl } from '../api/client'

export interface PlanTable { table_name: string; table_title?: string; columns?: Array<{ key: string; label: string }> }
export interface PlanRelation { id: string; source_table: string; target_table: string; relation_type: string }
export interface PlanDict { dict_code: string; dict_name: string; description?: string; options?: Array<{ value: string; label: string; color?: string }> }
export interface PlanPage { meta: { pageId: string; pageName: string; pageKind: string } & Record<string, unknown> }
export interface PlanBundle {
  module_name: string
  summary: string
  source: 'llm' | 'fallback'
  tables: PlanTable[]
  relations: PlanRelation[]
  dicts: PlanDict[]
  pages: PlanPage[]
}

export function useAiPlanStream() {
  const planning = ref(false)
  const elapsedSec = ref(0)
  const error = ref('')
  const steps = ref<string[]>([])
  const bundle = ref<PlanBundle | null>(null)
  let controller: AbortController | null = null
  let timer: number | null = null

  const stopTimer = () => { if (timer !== null) { clearInterval(timer); timer = null } }

  // 「取消生成」：中断当前 SSE fetch，触发 AbortError 并停止计时
  function cancelPlan() { controller?.abort() }

  // 解析单个 SSE 块：event: step 追加步骤文本，event: result 承载完整规划草案
  function handleSseBlock(block: string) {
    let event = ''
    let data = ''
    for (const line of block.split('\n')) {
      if (line.startsWith('event:')) event = line.slice(6).trim()
      else if (line.startsWith('data:')) data += line.slice(5).trim()
    }
    if (!event || !data) return
    let payload: Record<string, unknown>
    try {
      payload = JSON.parse(data) as Record<string, unknown>
    } catch {
      return
    }
    if (event === 'step') {
      steps.value.push(`步骤 ${String(payload.step)}：${String(payload.message)}`)
    } else if (event === 'result') {
      bundle.value = payload as unknown as PlanBundle
    }
  }

  // 消费 SSE 流：规划期间每秒递增 elapsedSec，结束/取消/卸载时清理定时器
  async function startPlan(prompt: string, token: string, projectId: string) {
    if (planning.value || !prompt) return
    planning.value = true
    error.value = ''
    steps.value = []
    bundle.value = null
    elapsedSec.value = 0
    controller = new AbortController()
    timer = window.setInterval(() => { elapsedSec.value += 1 }, 1000)
    try {
      const resp = await fetch(apiUrl(`/api/v1/pde/projects/${projectId}/ai-plan-module`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
        body: JSON.stringify({ prompt }),
        signal: controller.signal,
      })
      if (!resp.ok || !resp.body) throw new Error(`${resp.status} ${resp.statusText}`)
      const reader = resp.body.getReader()
      const decoder = new TextDecoder()
      let buf = ''
      for (;;) {
        const { done, value } = await reader.read()
        if (done) break
        buf += decoder.decode(value, { stream: true })
        const parts = buf.split('\n\n')
        buf = parts.pop() || ''
        for (const part of parts) handleSseBlock(part)
      }
      if (buf.trim()) handleSseBlock(buf)
      if (!bundle.value) error.value = '规划流意外中断，请重试'
    } catch (err) {
      const name = (err as { name?: string } | null)?.name
      error.value = name === 'AbortError' ? '已取消生成' : err instanceof Error ? err.message : String(err)
    } finally {
      stopTimer()
      controller = null
      planning.value = false
    }
  }

  onBeforeUnmount(() => { cancelPlan(); stopTimer() })

  return { planning, elapsedSec, error, steps, bundle, startPlan, cancelPlan }
}
