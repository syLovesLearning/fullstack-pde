<template>
  <div class="dwb-bar">
    <div class="dwb-steps">
      <div
        v-for="node in flowNodes"
        :key="node.id"
        class="dwb-step"
        :class="stepClass(node)"
        :title="`${node.title}（${NODE_TYPE_LABEL[node.type] || node.type}）`"
      >
        <span class="dwb-ico">{{ NODE_TYPE_ICON[node.type] || '•' }}</span>
        <span class="dwb-name">{{ node.title }}</span>
      </div>
    </div>
    <div class="dwb-ops">
      <template v-if="isDraftState">
        <button type="button" class="dwb-btn primary" @click="emitAction('submit')">提交审批</button>
      </template>
      <template v-else-if="activeNode">
        <template v-if="canApprove">
          <input
            v-model="comment"
            class="dwb-input"
            placeholder="审批意见（可留空）"
            @keyup.enter="emitAction('approve')"
          />
          <button type="button" class="dwb-btn primary" @click="emitAction('approve')">✓ 审批通过</button>
          <button type="button" class="dwb-btn danger" @click="emitAction('reject')">✕ 驳回重提</button>
        </template>
        <span v-else class="dwb-wait">⏳ 等待 {{ activeNode.config?.role || '指定角色' }} 审批</span>
      </template>
      <span v-else class="dwb-wait">当前状态：{{ currentStatus || 'draft' }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import type { PdeSchema, WorkflowNode } from '../types/pde';

/**
 * 007b: 演示态审批栏 —— 顶部横向审批节点步骤条 + 审批意见输入与动作按钮。
 * 高亮当前 pending_<nodeId> 节点；仅 admin 或节点配置角色可审批。
 */
const props = defineProps<{
  workflow: PdeSchema['workflow'];
  currentStatus: string;
  role: string;
  row: Record<string, any>;
}>();

const emit = defineEmits<{
  (e: 'action', payload: { action: 'submit' | 'approve' | 'reject'; comment: string }): void;
}>();

const NODE_TYPE_ICON: Record<string, string> = { start: '▶', condition: '⑃', approval: '👤', end: '🏁' };
const NODE_TYPE_LABEL: Record<string, string> = { start: '起点', condition: '条件分支', approval: '审批节点', end: '归档' };

const comment = ref('');
const flowNodes = computed(() => props.workflow?.nodes || []);
const activeNodeId = computed(() => props.currentStatus.match(/^pending_(.+)$/)?.[1] || '');
const activeNode = computed(() => flowNodes.value.find((n) => n.id === activeNodeId.value));
const isDraftState = computed(() => ['', 'draft', 'rejected'].includes(props.currentStatus));
const canApprove = computed(
  () => props.role === 'admin' || props.role === String(activeNode.value?.config?.role || '')
);

const stepClass = (node: WorkflowNode) => ({
  active: `pending_${node.id}` === props.currentStatus,
  done: props.currentStatus === 'approved' && node.type !== 'start',
  branch: node.type === 'condition',
  terminus: node.type === 'end',
});

const emitAction = (action: 'submit' | 'approve' | 'reject') => {
  emit('action', { action, comment: comment.value.trim() });
  comment.value = '';
};
</script>

<style scoped>
.dwb-bar { display: flex; align-items: center; justify-content: space-between; gap: 14px; background: linear-gradient(90deg, #eef2ff, #f8fafc); border: 1px solid #c7d2fe; border-radius: 8px; padding: 10px 14px; flex-wrap: wrap; }
.dwb-steps { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; flex: 1; min-width: 260px; }
.dwb-step { display: flex; align-items: center; gap: 5px; padding: 4px 10px; border-radius: 999px; border: 1px solid #cbd5e1; background: #fff; font-size: 11px; color: #64748b; }
.dwb-step.branch { border-style: dashed; }
.dwb-step.active { border-color: #f59e0b; background: #fef3c7; color: #92400e; font-weight: 700; }
.dwb-step.done { border-color: #10b981; background: #dcfce7; color: #166534; }
.dwb-step.terminus { border-color: #94a3b8; background: #f1f5f9; }
.dwb-ops { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.dwb-input { width: 180px; padding: 5px 10px; border: 1px solid #cbd5e1; border-radius: 5px; font-size: 12px; }
.dwb-btn { padding: 5px 12px; border-radius: 6px; font-size: 12px; cursor: pointer; border: 1px solid #cbd5e1; background: #fff; }
.dwb-btn.primary { background: #2563eb; border-color: #2563eb; color: #fff; font-weight: 600; }
.dwb-btn.danger { background: #fff; border-color: #dc2626; color: #dc2626; }
.dwb-wait { font-size: 12px; color: #92400e; background: #fef3c7; border: 1px solid #f59e0b; padding: 3px 10px; border-radius: 999px; }
</style>
