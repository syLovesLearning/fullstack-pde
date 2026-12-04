<template>
  <div class="flow-board">
    <div class="flow-toolbar">
      <span>流程名称：{{ workflow.name }}</span>
      <div class="flow-actions">
        <button @click="$emit('add-node', 'condition')">+ 条件分支</button>
        <button @click="$emit('add-node', 'approval')">+ 审批节点</button>
        <button @click="$emit('add-node', 'end')">+ 结束节点</button>
      </div>
    </div>
    <div class="flow-scroll">
      <div class="flow-stage" :style="{ minWidth: stageWidth + 'px' }">
        <svg class="flow-lines" :style="{ width: stageWidth + 'px' }">
          <g v-for="edge in workflow.edges" :key="edge.id">
            <line v-bind="getLineCoords(edge)" stroke="#64748b" stroke-width="2" />
            <text v-if="edge.label" v-bind="getLabelPos(edge)" fill="#2563eb" font-size="12">{{ edge.label }}</text>
          </g>
        </svg>
        <div
          v-for="node in workflow.nodes"
          :key="node.id"
          class="flow-node"
          :class="[node.type, { selected: node.id === selectedId, 'ai-changed': highlightNodeIds?.includes(node.id) }]"
          :style="{ left: `${node.position.x}px`, top: `${node.position.y}px` }"
          @mousedown="dragNode($event, node)"
          @click.stop="$emit('select', node.id)"
        >
          <div class="node-top">
            <span class="type-pill" :class="node.type">{{ typeLabel(node.type) }}</span>
            <div class="node-ops">
              <button class="cite-btn" @mousedown.stop @click.stop="$emit('cite', node)">引用</button>
              <button
                v-if="workflow.nodes.length > 1"
                class="del-btn"
                title="删除节点"
                @mousedown.stop
                @click.stop="$emit('remove-node', node.id)"
              >✕</button>
            </div>
          </div>
          <div class="node-title">{{ node.title }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { PdeSchema, WorkflowEdge, WorkflowNode } from '../types/pde';

const props = defineProps<{ workflow: PdeSchema['workflow']; selectedId: string; highlightNodeIds?: string[] }>();
const emit = defineEmits<{
  (e: 'select', id: string): void;
  (e: 'add-node', type?: 'condition' | 'approval' | 'end'): void;
  (e: 'remove-node', id: string): void;
  (e: 'move-node', id: string, pos: { x: number; y: number }): void;
  (e: 'cite', node: WorkflowNode): void;
}>();

const stageWidth = computed(() => {
  const maxX = props.workflow.nodes.reduce((m, n) => Math.max(m, n.position.x + 200), 900);
  return maxX;
});

const typeLabel = (t: WorkflowNode['type']) => ({ start: '开始', condition: '条件分支', approval: '人工审批', end: '结束' }[t] || t);
const findNode = (id: string) => props.workflow.nodes.find((n) => n.id === id);
const getLineCoords = (edge: WorkflowEdge) => {
  const s = findNode(edge.source), t = findNode(edge.target);
  return { x1: (s?.position.x ?? 0) + 140, y1: (s?.position.y ?? 0) + 28, x2: t?.position.x ?? 0, y2: (t?.position.y ?? 0) + 28 };
};
const getLabelPos = (edge: WorkflowEdge) => {
  const c = getLineCoords(edge);
  return { x: (c.x1 + c.x2) / 2 - 16, y: (c.y1 + c.y2) / 2 - 6 };
};
const dragNode = (e: MouseEvent, node: WorkflowNode) => {
  const sx = e.clientX, sy = e.clientY, ox = node.position.x, oy = node.position.y;
  const onMove = (ev: MouseEvent) => emit('move-node', node.id, { x: Math.max(0, ox + ev.clientX - sx), y: Math.max(0, oy + ev.clientY - sy) });
  const onUp = () => { window.removeEventListener('mousemove', onMove); window.removeEventListener('mouseup', onUp); };
  window.addEventListener('mousemove', onMove);
  window.addEventListener('mouseup', onUp);
};
</script>

<style scoped>
.flow-board { border: 1px solid #cbd5e1; border-radius: 8px; background: #f8fafc; overflow: hidden; }
.flow-toolbar { display: flex; justify-content: space-between; align-items: center; padding: 8px 12px; background: #fff; border-bottom: 1px solid #e2e8f0; font-size: 13px; }
.flow-actions { display: flex; gap: 6px; }
.flow-actions button { padding: 4px 8px; border: 1px solid #cbd5e1; background: #fff; border-radius: 4px; cursor: pointer; font-size: 12px; }
.flow-actions button:hover { background: #eff6ff; color: #1d4ed8; }
.flow-scroll { overflow: auto; }
.flow-stage { position: relative; height: 460px; }
.flow-lines { position: absolute; top: 0; left: 0; height: 100%; pointer-events: none; }
.flow-node { position: absolute; width: 148px; padding: 8px; border-radius: 6px; background: #fff; border: 1.5px solid #94a3b8; cursor: move; font-size: 12px; }
.flow-node.start { border-color: #16a34a; background: #f0fdf4; }
.flow-node.condition { border-color: #f59e0b; background: #fffbeb; }
.flow-node.approval { border-color: #2563eb; background: #eff6ff; }
.flow-node.end { border-color: #7c3aed; background: #f5f3ff; }
.type-pill { padding: 1px 6px; border-radius: 999px; font-size: 10px; font-weight: 600; }
.type-pill.start { background: #dcfce7; color: #15803d; }
.type-pill.condition { background: #fef3c7; color: #b45309; }
.type-pill.approval { background: #dbeafe; color: #1d4ed8; }
.type-pill.end { background: #ede9fe; color: #6d28d9; }
.flow-node.selected { box-shadow: 0 0 0 2px #2563eb; }
.flow-node.ai-changed { border-color: #f59e0b; background: #fffbeb; box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.2); }
.node-top { display: flex; justify-content: space-between; align-items: center; font-size: 10px; color: #64748b; }
.node-ops { display: flex; align-items: center; gap: 4px; }
.cite-btn { border: 1px solid #cbd5e1; background: #fff; color: #2563eb; border-radius: 3px; padding: 0 4px; font-size: 10px; cursor: pointer; }
.del-btn { border: none; background: transparent; color: #ef4444; cursor: pointer; font-size: 11px; padding: 0 2px; }
.node-title { font-weight: 600; margin-top: 2px; }
</style>
