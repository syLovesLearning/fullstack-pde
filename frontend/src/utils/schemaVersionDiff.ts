import type { EntityField, PdeBlock, PdeSchema } from '../types/pde';
import { buildPageNodeBundle } from './frontendExporter';
import { generateBackendPageFiles } from './backendExporter';

export interface DiffPatchItem {
  id: string;
  category: 'meta' | 'field' | 'block' | 'workflow';
  op: 'add' | 'remove' | 'patch' | 'move';
  targetKey: string;
  title: string;
  summary: string;
  detailLines: string[];
  payload?: any;
}

export interface LineDiffRow {
  type: 'same' | 'add' | 'del';
  oldLine?: number;
  newLine?: number;
  text: string;
}

export interface SchemaDiffReport {
  patches: DiffPatchItem[];
  stats: { added: number; patched: number; removed: number; moved: number };
  vueCodeDiff: LineDiffRow[];
  backendSqlDiff: LineDiffRow[];
}

export function computeLineDiff(oldText: string, newText: string): LineDiffRow[] {
  const a = oldText.split('\n');
  const b = newText.split('\n');
  const m = a.length;
  const n = b.length;
  const dp: number[][] = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
  for (let i = m - 1; i >= 0; i--) {
    for (let j = n - 1; j >= 0; j--) {
      dp[i][j] = a[i] === b[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
    }
  }
  const rows: LineDiffRow[] = [];
  let i = 0;
  let j = 0;
  while (i < m && j < n) {
    if (a[i] === b[j]) {
      rows.push({ type: 'same', oldLine: i + 1, newLine: j + 1, text: a[i] });
      i++;
      j++;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      rows.push({ type: 'del', oldLine: i + 1, text: a[i] });
      i++;
    } else {
      rows.push({ type: 'add', newLine: j + 1, text: b[j] });
      j++;
    }
  }
  while (i < m) {
    rows.push({ type: 'del', oldLine: i + 1, text: a[i++] });
  }
  while (j < n) {
    rows.push({ type: 'add', newLine: j + 1, text: b[j++] });
  }
  return rows;
}

export function diffPageSchemas(base: PdeSchema, target: PdeSchema, allPages: PdeSchema[]): SchemaDiffReport {
  const patches: DiffPatchItem[] = [];

  // 1. Keyed Field Diff (Vue v-for :key style)
  const baseFields: EntityField[] = base.domainModel?.entities?.[0]?.fields || [];
  const targetFields: EntityField[] = target.domainModel?.entities?.[0]?.fields || [];
  const baseFieldMap = new Map(baseFields.map((f) => [f.key, f]));
  const targetFieldMap = new Map(targetFields.map((f) => [f.key, f]));

  for (const tf of targetFields) {
    const bf = baseFieldMap.get(tf.key);
    if (!bf) {
      patches.push({
        id: `field:add:${tf.key}`,
        category: 'field',
        op: 'add',
        targetKey: tf.key,
        title: `新增字段「${tf.label}」(${tf.key})`,
        summary: `类型 ${tf.type} / 控件 ${tf.uiComponent || 'input'}`,
        detailLines: [`+ key: ${tf.key}, label: "${tf.label}", type: ${tf.type}, required: ${Boolean(tf.required)}`],
        payload: tf,
      });
    } else {
      const diffs: string[] = [];
      if (bf.label !== tf.label) diffs.push(`名称: "${bf.label}" → "${tf.label}"`);
      if (bf.type !== tf.type) diffs.push(`类型: ${bf.type} → ${tf.type}`);
      if ((bf.uiComponent || 'input') !== (tf.uiComponent || 'input')) diffs.push(`控件: ${bf.uiComponent || 'input'} → ${tf.uiComponent || 'input'}`);
      if (Boolean(bf.required) !== Boolean(tf.required)) diffs.push(`必填: ${Boolean(bf.required)} → ${Boolean(tf.required)}`);
      if (Boolean(bf.searchable) !== Boolean(tf.searchable)) diffs.push(`可检索: ${Boolean(bf.searchable)} → ${Boolean(tf.searchable)}`);
      if (JSON.stringify(bf.computeSpec || null) !== JSON.stringify(tf.computeSpec || null)) diffs.push('计算公式已更新');
      if (diffs.length) {
        patches.push({
          id: `field:patch:${tf.key}`,
          category: 'field',
          op: 'patch',
          targetKey: tf.key,
          title: `修改字段「${tf.label}」(${tf.key})`,
          summary: diffs.join('；'),
          detailLines: diffs.map((d) => `~ ${d}`),
          payload: tf,
        });
      }
    }
  }
  for (const bf of baseFields) {
    if (!targetFieldMap.has(bf.key)) {
      patches.push({
        id: `field:remove:${bf.key}`,
        category: 'field',
        op: 'remove',
        targetKey: bf.key,
        title: `删除字段「${bf.label}」(${bf.key})`,
        summary: '该字段在目标版本中已移除',
        detailLines: [`- 移除字段 ${bf.key} (${bf.label})`],
      });
    }
  }

  // 2. Keyed Block & Grid Layout Diff
  const baseBlocks = base.blocks || [];
  const targetBlocks = target.blocks || [];
  const baseBlkMap = new Map(baseBlocks.map((b) => [b.id, b]));
  const targetBlkMap = new Map(targetBlocks.map((b) => [b.id, b]));

  for (const tb of targetBlocks) {
    const bb = baseBlkMap.get(tb.id);
    if (!bb) {
      patches.push({
        id: `block:add:${tb.id}`,
        category: 'block',
        op: 'add',
        targetKey: tb.id,
        title: `新增区块 [${tb.type}] ${tb.title}`,
        summary: `网格位置 (${tb.grid?.x ?? 0}, ${tb.grid?.y ?? 0})`,
        detailLines: [`+ [${tb.type}] ${tb.title} @ x=${tb.grid?.x ?? 0}, y=${tb.grid?.y ?? 0}`],
        payload: tb,
      });
    } else {
      const moved = (bb.grid?.x ?? 0) !== (tb.grid?.x ?? 0) || (bb.grid?.y ?? 0) !== (tb.grid?.y ?? 0);
      const propsChanged = JSON.stringify(bb.props || {}) !== JSON.stringify(tb.props || {}) || bb.title !== tb.title;
      if (moved) {
        patches.push({
          id: `block:move:${tb.id}`,
          category: 'block',
          op: 'move',
          targetKey: tb.id,
          title: `位移区块 [${tb.type}] ${tb.title}`,
          summary: `网格坐标 (${bb.grid?.x ?? 0},${bb.grid?.y ?? 0}) → (${tb.grid?.x ?? 0},${tb.grid?.y ?? 0})`,
          detailLines: [`↕ y: ${bb.grid?.y ?? 0} → ${tb.grid?.y ?? 0}, x: ${bb.grid?.x ?? 0} → ${tb.grid?.x ?? 0}`],
          payload: tb,
        });
      }
      if (propsChanged) {
        patches.push({
          id: `block:patch:${tb.id}`,
          category: 'block',
          op: 'patch',
          targetKey: tb.id,
          title: `配置变更 [${tb.type}] ${tb.title}`,
          summary: '区块标题、绑定列或按钮动作已更新',
          detailLines: [`~ [${tb.type}] ${tb.title} props 已更新`],
          payload: tb,
        });
      }
    }
  }
  for (const bb of baseBlocks) {
    if (!targetBlkMap.has(bb.id)) {
      patches.push({
        id: `block:remove:${bb.id}`,
        category: 'block',
        op: 'remove',
        targetKey: bb.id,
        title: `删除区块 [${bb.type}] ${bb.title}`,
        summary: '该区块在目标版本中已移除',
        detailLines: [`- 移除区块 [${bb.type}] ${bb.title}`],
      });
    }
  }

  // 3. Compile both versions to Vue3 & Backend DDL to compute exact code diff
  const baseVue = buildPageNodeBundle(base, allPages).vueFile;
  const baseBundle = buildPageNodeBundle(base, allPages);
  const targetBundle = buildPageNodeBundle(target, allPages);
  const vueCodeDiff = computeLineDiff(baseBundle.files[baseVue] || '', targetBundle.files[targetBundle.vueFile] || '');

  const baseBe = generateBackendPageFiles(base);
  const targetBe = generateBackendPageFiles(target);
  const baseSqlKey = Object.keys(baseBe.safeFiles).find((k) => k.endsWith('.sql')) || '';
  const targetSqlKey = Object.keys(targetBe.safeFiles).find((k) => k.endsWith('.sql')) || '';
  const backendSqlDiff = computeLineDiff(baseBe.safeFiles[baseSqlKey] || '', targetBe.safeFiles[targetSqlKey] || '');

  return {
    patches,
    stats: {
      added: patches.filter((p) => p.op === 'add').length,
      patched: patches.filter((p) => p.op === 'patch').length,
      removed: patches.filter((p) => p.op === 'remove').length,
      moved: patches.filter((p) => p.op === 'move').length,
    },
    vueCodeDiff,
    backendSqlDiff,
  };
}

export function applySelectedPatches(current: PdeSchema, selectedPatches: DiffPatchItem[]): PdeSchema {
  const next: PdeSchema = JSON.parse(JSON.stringify(current));
  const ent = next.domainModel?.entities?.[0];
  for (const p of selectedPatches) {
    if (p.category === 'field' && ent) {
      if (p.op === 'add' && p.payload) {
        if (!ent.fields.some((f) => f.key === p.targetKey)) ent.fields.push(JSON.parse(JSON.stringify(p.payload)));
      } else if (p.op === 'patch' && p.payload) {
        const idx = ent.fields.findIndex((f) => f.key === p.targetKey);
        if (idx >= 0) ent.fields[idx] = JSON.parse(JSON.stringify(p.payload));
      } else if (p.op === 'remove') {
        ent.fields = ent.fields.filter((f) => f.key !== p.targetKey);
      }
    } else if (p.category === 'block') {
      if (p.op === 'add' && p.payload) {
        if (!next.blocks.some((b) => b.id === p.targetKey)) next.blocks.push(JSON.parse(JSON.stringify(p.payload)));
      } else if ((p.op === 'patch' || p.op === 'move') && p.payload) {
        const idx = next.blocks.findIndex((b) => b.id === p.targetKey);
        if (idx >= 0) next.blocks[idx] = JSON.parse(JSON.stringify(p.payload));
      } else if (p.op === 'remove') {
        next.blocks = next.blocks.filter((b) => b.id !== p.targetKey);
      }
    }
  }
  return next;
}
