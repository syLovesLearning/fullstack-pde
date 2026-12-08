<template>
  <div :key="renderTick" class="studio-err-boundary">
    <slot v-if="!errMsg" />
    <div v-else class="err-boundary-card">
      <strong>⚠ 弹窗组件运行异常，已隔离错误防止拖垮画布</strong>
      <p class="err-msg">{{ errMsg }}</p>
      <button @click="resetError">重试</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onErrorCaptured, ref } from 'vue'

// Vue 错误边界：捕获弹窗子组件异常并隔离，返回 false 阻止异常继续向 Studio 冒泡
const errMsg = ref('')
const renderTick = ref(0)

onErrorCaptured((err) => {
  errMsg.value = err instanceof Error ? `${err.name}: ${err.message}` : String(err)
  renderTick.value += 1
  return false
})

// 清空错误并递增 renderTick 触发子树重渲染
function resetError() {
  errMsg.value = ''
  renderTick.value += 1
}
</script>

<style scoped>
.studio-err-boundary { display: contents; }
.err-boundary-card { position: fixed; top: 60px; left: 50%; transform: translateX(-50%); z-index: 3000; width: min(520px, 90vw); background: #fff; border: 1px solid #fca5a5; border-radius: 10px; padding: 14px 16px; box-shadow: 0 12px 32px rgba(185, 28, 28, 0.18); display: flex; flex-direction: column; gap: 8px; }
.err-boundary-card strong { color: #b91c1c; font-size: 13px; }
.err-msg { margin: 0; font-size: 12px; color: #7f1d1d; background: #fef2f2; border-radius: 6px; padding: 6px 8px; max-height: 96px; overflow: auto; word-break: break-all; }
.err-boundary-card button { align-self: flex-end; padding: 5px 14px; border: 1px solid #b91c1c; background: #dc2626; color: #fff; border-radius: 6px; cursor: pointer; font-size: 12px; }
.err-boundary-card button:hover { background: #b91c1c; }
</style>
