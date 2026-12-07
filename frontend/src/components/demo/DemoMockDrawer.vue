<template>
  <aside class="mock-drawer">
    <div class="md-tabs">
      <button :class="{ active: drawerTab === 'apis' }" @click="drawerTab = 'apis'">
        🔌 接口模拟 ({{ pageEndpoints.length }})
      </button>
      <button :class="{ active: drawerTab === 'data' }" @click="drawerTab = 'data'">
        📊 Mock 数据 ({{ mockCount }})
      </button>
      <button :class="{ active: drawerTab === 'logs' }" @click="drawerTab = 'logs'">
        📜 调用日志 ({{ apiLogs.length }})
      </button>
    </div>

    <div v-if="drawerTab === 'apis'" class="md-pane">
      <div class="md-tip">自动扫描当前页字段 `apiSource` 与按钮 `targetApi/actionConfig`，点击「模拟调用」实时响应并联动表格：</div>
      <div v-for="(ep, idx) in pageEndpoints" :key="idx" class="ep-card">
        <div class="ep-top">
          <span class="m-tag" :class="ep.method.toLowerCase()">{{ ep.method }}</span>
          <code class="ep-url">{{ ep.url }}</code>
        </div>
        <div class="ep-meta">{{ ep.source }} · {{ ep.desc }}</div>
        <button type="button" class="ep-run-btn" @click="$emit('test-endpoint', ep)">▶ 模拟调用此接口</button>
      </div>
    </div>

    <div v-else-if="drawerTab === 'data'" class="md-pane">
      <div class="md-ops">
        <button type="button" class="mini-op-btn" @click="$emit('regenerate-mock', 5)">+ 生成 5 条</button>
        <button type="button" class="mini-op-btn" @click="$emit('regenerate-mock', 10)">+ 生成 10 条</button>
        <button type="button" class="mini-op-btn primary" @click="$emit('apply-mock-json', localJson)">应用 JSON</button>
      </div>
      <textarea v-model="localJson" class="mock-json-editor"></textarea>
    </div>

    <div v-else class="md-pane">
      <div class="md-ops">
        <span>共拦截 {{ apiLogs.length }} 次模拟调用</span>
        <button type="button" class="mini-op-btn" @click="$emit('clear-logs')">清空日志</button>
      </div>
      <div v-if="!apiLogs.length" class="md-empty">点击画布按钮或接口测试后，在此查看完整请求体与返回 JSON。</div>
      <div v-for="lg in apiLogs" :key="lg.id" class="log-card">
        <div class="log-head">
          <span class="m-tag" :class="lg.method.toLowerCase()">{{ lg.method }}</span>
          <strong>{{ lg.url }}</strong>
          <span class="ok-pill">{{ lg.status }} · {{ lg.durationMs }}ms</span>
        </div>
        <div class="log-sum">{{ lg.time }} · {{ lg.summary }}</div>
        <details>
          <summary>查看 Request / Response JSON</summary>
          <pre>REQ: {{ JSON.stringify(lg.requestPayload, null, 2) }}
RES: {{ JSON.stringify(lg.responseBody, null, 2) }}</pre>
        </details>
      </div>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue';
import type { MockApiLog } from '../../utils/mockApiEngine';

const props = defineProps<{
  pageEndpoints: Array<{ method: string; url: string; source: string; desc: string }>;
  mockCount: number;
  mockJsonText: string;
  apiLogs: MockApiLog[];
}>();

defineEmits<{
  (e: 'test-endpoint', ep: { method: string; url: string }): void;
  (e: 'regenerate-mock', count: number): void;
  (e: 'apply-mock-json', jsonText: string): void;
  (e: 'clear-logs'): void;
}>();

const drawerTab = ref<'apis' | 'data' | 'logs'>('apis');
const localJson = ref(props.mockJsonText);
watch(() => props.mockJsonText, (v) => { localJson.value = v; });
</script>

<style src="./demoPreview.css" scoped></style>
