<script setup lang="ts">
import { ref } from 'vue'
import { apiUrl } from '../api/client'

const props = defineProps<{ token: string }>()

const method = ref<'GET' | 'POST'>('GET')
const path = ref('/api/v1/pde/projects')
const bodyText = ref('{}')
const respText = ref('')
const statusText = ref('')
const loading = ref(false)

const PRESETS = [
  { label: '健康检查', method: 'GET' as const, path: '/health', body: '' },
  { label: '当前用户', method: 'GET' as const, path: '/api/v1/auth/me', body: '' },
  { label: 'PDE 项目列表', method: 'GET' as const, path: '/api/v1/pde/projects', body: '' },
]

function applyPreset(p: (typeof PRESETS)[number]) {
  method.value = p.method
  path.value = p.path
  bodyText.value = p.body || '{}'
}

async function send() {
  loading.value = true
  statusText.value = ''
  respText.value = ''
  const t0 = performance.now()
  try {
    const headers: Record<string, string> = { Authorization: `Bearer ${props.token}` }
    if (method.value === 'POST') headers['Content-Type'] = 'application/json'
    const resp = await fetch(apiUrl(path.value), {
      method: method.value,
      headers,
      body: method.value === 'POST' ? bodyText.value : undefined,
    })
    const ms = Math.round(performance.now() - t0)
    statusText.value = `HTTP ${resp.status} · ${ms}ms`
    const txt = await resp.text()
    try {
      respText.value = JSON.stringify(JSON.parse(txt), null, 2)
    } catch {
      respText.value = txt
    }
  } catch (err) {
    statusText.value = '请求异常'
    respText.value = err instanceof Error ? err.message : String(err)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="api-card">
    <div class="presets">
      <button v-for="p in PRESETS" :key="p.label" class="btn" @click="applyPreset(p)">
        {{ p.method }} · {{ p.label }}
      </button>
    </div>
    <div class="req-row">
      <select v-model="method" class="sel">
        <option value="GET">GET</option>
        <option value="POST">POST</option>
      </select>
      <input v-model="path" class="url-inp" />
      <button class="btn btn-primary" :disabled="loading" @click="send">
        {{ loading ? '请求中...' : '发送请求' }}
      </button>
    </div>
    <textarea v-if="method === 'POST'" v-model="bodyText" class="code-box" rows="5"></textarea>
    <div v-if="statusText" class="status-bar">{{ statusText }}</div>
    <pre class="resp-box">{{ respText || '点击「发送请求」查看后端响应...' }}</pre>
  </div>
</template>

<style scoped>
.api-card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px; display: flex; flex-direction: column; gap: 12px; }
.presets { display: flex; gap: 8px; flex-wrap: wrap; }
.req-row { display: flex; gap: 8px; }
.sel { padding: 8px 10px; border: 1px solid var(--border); border-radius: 8px; background: #fff; }
.url-inp { flex: 1; padding: 8px 10px; border: 1px solid var(--border); border-radius: 8px; font-family: monospace; font-size: 13px; }
.code-box { width: 100%; font-family: monospace; font-size: 12px; padding: 10px; border: 1px solid var(--border); border-radius: 8px; }
.status-bar { font-size: 12px; font-weight: 600; color: var(--primary); }
.resp-box { margin: 0; background: #0f172a; color: #e2e8f0; padding: 14px; border-radius: 8px; font-size: 12px; overflow: auto; max-height: 460px; }
</style>
