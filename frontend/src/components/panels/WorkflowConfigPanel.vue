<template>
  <div v-if="node" class="panel-card">
    <div class="panel-title">流程节点 · {{ node.id }}</div>
    <div class="field-row">
      <label>节点类型</label>
      <select v-model="node.type">
        <option value="start">开始 (start)</option>
        <option value="condition">条件分支 (condition)</option>
        <option value="approval">人工审批 (approval)</option>
        <option value="end">结束 (end)</option>
      </select>
    </div>
    <div class="field-row"><label>节点名称</label><input v-model="node.title" /></div>
    <div v-if="node.type === 'condition'" class="field-row"><label>分支表达式</label><input v-model="node.config.expression" /></div>
    <div v-if="node.type === 'approval'" class="field-row"><label>审批角色</label><input v-model="node.config.role" /></div>

    <div class="edge-box">
      <div class="sub-title">出线管理（从此节点流向）</div>
      <div v-for="edge in outgoingEdges" :key="edge.id" class="edge-row">
        <span class="edge-target">→ {{ getNodeTitle(edge.target) }}</span>
        <input v-model="edge.label" class="edge-lbl" placeholder="分支标签" />
        <button class="del-sm" @click="removeEdge(edge.id)">删线</button>
      </div>
      <div v-if="!outgoingEdges.length" class="empty-edge">暂无出线，可在下方添加连线</div>
      <div class="edge-add">
        <select v-model="newTargetId">
          <option value="">选择目标节点...</option>
          <option v-for="cand in targetCandidates" :key="cand.id" :value="cand.id">{{ cand.title }} ({{ cand.id }})</option>
        </select>
        <input v-model="newEdgeLabel" placeholder="分支标签（可选）" />
        <button class="add-btn" :disabled="!newTargetId" @click="addEdge">+ 连线</button>
      </div>
    </div>
  </div>
  <div v-else class="panel-card">
    <div class="panel-title">流程设置</div>
    <div class="field-row"><label>流程名称</label><input v-model="workflow.name" /></div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import type { PdeSchema, WorkflowNode } from '../../types/pde';

const props = defineProps<{ node?: WorkflowNode; workflow: PdeSchema['workflow'] }>();
const newTargetId = ref('');
const newEdgeLabel = ref('');

const outgoingEdges = computed(() =>
  props.node ? props.workflow.edges.filter((e) => e.source === props.node!.id) : [],
);
const targetCandidates = computed(() =>
  props.node ? props.workflow.nodes.filter((n) => n.id !== props.node!.id) : [],
);
const getNodeTitle = (id: string) => props.workflow.nodes.find((n) => n.id === id)?.title || id;

const addEdge = () => {
  if (!props.node || !newTargetId.value) return;
  props.workflow.edges.push({
    id: `e_${Date.now().toString().slice(-4)}`,
    source: props.node.id,
    target: newTargetId.value,
    label: newEdgeLabel.value.trim(),
  });
  newTargetId.value = '';
  newEdgeLabel.value = '';
};

const removeEdge = (edgeId: string) => {
  props.workflow.edges = props.workflow.edges.filter((e) => e.id !== edgeId);
};
</script>

<style scoped>
.panel-card { display: flex; flex-direction: column; gap: 10px; font-size: 12px; }
.panel-title { font-weight: 700; color: #1e293b; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; }
.field-row { display: flex; flex-direction: column; gap: 4px; }
input, select { width: 100%; padding: 5px 8px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 12px; }
.edge-box { margin-top: 6px; padding-top: 8px; border-top: 1px dashed #cbd5e1; display: flex; flex-direction: column; gap: 6px; }
.sub-title { font-weight: 600; color: #334155; }
.edge-row { display: flex; align-items: center; gap: 6px; background: #fff; padding: 4px 6px; border: 1px solid #e2e8f0; border-radius: 4px; }
.edge-target { font-size: 11px; color: #1e293b; white-space: nowrap; }
.edge-lbl { flex: 1; padding: 3px 6px; font-size: 11px; }
.del-sm { border: none; background: #fee2e2; color: #dc2626; padding: 2px 6px; border-radius: 4px; cursor: pointer; font-size: 11px; flex-shrink: 0; }
.empty-edge { font-size: 11px; color: #94a3b8; }
.edge-add { display: flex; flex-direction: column; gap: 6px; background: #fff; padding: 8px; border: 1px solid #e2e8f0; border-radius: 6px; }
.add-btn { padding: 5px 10px; background: #2563eb; color: #fff; border: none; border-radius: 4px; cursor: pointer; font-size: 12px; }
.add-btn:disabled { opacity: 0.5; cursor: not-allowed; }
</style>
