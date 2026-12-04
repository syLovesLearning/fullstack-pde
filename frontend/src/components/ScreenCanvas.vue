<template>
  <div class="screen-wrap" :class="screenView.canvas.theme">
    <div class="screen-header">{{ screenView.title }} ({{ screenView.canvas.width }}×{{ screenView.canvas.height }})</div>
    <div class="screen-grid">
      <div
        v-for="blk in screenView.blocks"
        :key="blk.id"
        class="screen-card"
        :class="{ selected: blk.id === selectedId, 'ai-changed': highlightBlockIds?.includes(blk.id) }"
        :style="{ gridColumn: `span ${blk.grid.w}` }"
        @click="$emit('select', blk.id)"
      >
        <div class="card-title"><span>{{ blk.title }}</span><button class="cite-btn" @click.stop="$emit('cite', blk)">引用</button></div>
        <div v-if="blk.type === 'StatCards'" class="kpi-row">
          <div v-for="item in blk.props.items" :key="item.label" class="kpi-box">
            <div class="kpi-val">{{ item.value }}</div>
            <div class="kpi-lbl">{{ item.label }}</div>
          </div>
        </div>
        <div v-else class="chart-placeholder">
          <span>[ECharts {{ (blk.props.chartType || 'line').toUpperCase() }} | X: {{ blk.props.xAxis || '-' }} / Y: {{ blk.props.yAxis || '-' }}]</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { PdeBlock, PdeSchema } from '../types/pde';
defineProps<{ screenView: PdeSchema['screenView']; selectedId: string; highlightBlockIds?: string[] }>();
defineEmits<{ (e: 'select', id: string): void; (e: 'cite', blk: PdeBlock): void }>();
</script>

<style scoped>
.screen-wrap { background: #0f172a; color: #e2e8f0; border-radius: 8px; padding: 16px; min-height: 460px; }
.screen-wrap.light-clean { background: #f1f5f9; color: #0f172a; border: 1px solid #cbd5e1; }
.screen-header { text-align: center; font-size: 16px; font-weight: 700; color: #38bdf8; margin-bottom: 14px; letter-spacing: 1px; }
.screen-wrap.light-clean .screen-header { color: #1d4ed8; }
.screen-grid { display: grid; grid-template-columns: repeat(12, 1fr); gap: 12px; }
.screen-card { background: rgba(30, 41, 59, 0.9); border: 1px solid #334155; border-radius: 6px; padding: 12px; cursor: pointer; }
.screen-wrap.light-clean .screen-card { background: #fff; border-color: #cbd5e1; }
.screen-card.selected { border-color: #38bdf8; box-shadow: 0 0 8px rgba(56, 189, 248, 0.4); }
.screen-card.ai-changed { border: 2px solid #f59e0b; box-shadow: 0 0 10px rgba(245, 158, 11, 0.35); }
.card-title { font-size: 13px; color: #94a3b8; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; }
.cite-btn { border: 1px solid #475569; background: rgba(15,23,42,.5); color: #38bdf8; border-radius: 4px; padding: 1px 6px; font-size: 11px; cursor: pointer; }
.kpi-row { display: flex; gap: 16px; }
.kpi-box { flex: 1; background: #0f172a; padding: 10px; border-radius: 4px; text-align: center; }
.screen-wrap.light-clean .kpi-box { background: #f8fafc; border: 1px solid #e2e8f0; }
.kpi-val { font-size: 20px; font-weight: 700; color: #38bdf8; }
.screen-wrap.light-clean .kpi-val { color: #2563eb; }
.kpi-lbl { font-size: 12px; color: #94a3b8; margin-top: 4px; }
.chart-placeholder { height: 180px; display: flex; align-items: center; justify-content: center; border: 1px dashed #475569; color: #94a3b8; font-size: 13px; }
</style>
