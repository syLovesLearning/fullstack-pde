import type { EntityField, PdeBlock, PdeSchema, WorkflowEdge, WorkflowNode } from '../types/pde';

export type DiffStatus = 'added' | 'removed' | 'modified';

export interface MetaDiffItem {
  key: string;
  label: string;
  before: string;
  after: string;
}

export interface FieldDiffItem {
  key: string;
  label: string;
  status: DiffStatus;
  changes: string[];
  before?: EntityField;
  after?: EntityField;
}

export interface BlockDiffItem {
  id: string;
  title: string;
  type: string;
  status: DiffStatus;
  changes: string[];
}

export interface WorkflowNodeDiffItem {
  id: string;
  title: string;
  type: string;
  status: DiffStatus;
  changes: string[];
}

export interface SchemaDiffResult {
  metaDiffs: MetaDiffItem[];
  fieldDiffs: FieldDiffItem[];
  blockDiffs: BlockDiffItem[];
  workflowNodeDiffs: WorkflowNodeDiffItem[];
  edgeSummary: { added: number; removed: number };
  totalChanges: number;
}

function stableJson(val: unknown): string {
  if (val === undefined) return '';
  return JSON.stringify(val);
}

function diffFields(beforeFields: EntityField[], afterFields: EntityField[]): FieldDiffItem[] {
  const beforeMap = new Map(beforeFields.map((f) => [f.key, f]));
  const afterMap = new Map(afterFields.map((f) => [f.key, f]));
  const result: FieldDiffItem[] = [];

  for (const af of afterFields) {
    const bf = beforeMap.get(af.key);
    if (!bf) {
      result.push({
        key: af.key,
        label: af.label || af.key,
        status: 'added',
        changes: [`类型: ${af.type}`, `组件: ${af.uiComponent || 'input'}`],
        after: af,
      });
      continue;
    }
    const changes: string[] = [];
    if (bf.label !== af.label) changes.push(`中文名: ${bf.label} → ${af.label}`);
    if (bf.type !== af.type) changes.push(`类型: ${bf.type} → ${af.type}`);
    if ((bf.uiComponent || 'input') !== (af.uiComponent || 'input')) {
      changes.push(`组件: ${bf.uiComponent || 'input'} → ${af.uiComponent || 'input'}`);
    }
    if (Boolean(bf.required) !== Boolean(af.required)) {
      changes.push(`必填: ${bf.required ? '是' : '否'} → ${af.required ? '是' : '否'}`);
    }
    if ((bf.sourceType || 'user_input') !== (af.sourceType || 'user_input')) {
      changes.push(`来源: ${bf.sourceType || 'user_input'} → ${af.sourceType || 'user_input'}`);
    }
    if ((bf.statusState || 'confirmed') !== (af.statusState || 'confirmed')) {
      changes.push(`状态: ${bf.statusState || 'confirmed'} → ${af.statusState || 'confirmed'}`);
    }
    if ((bf.rule || '') !== (af.rule || '')) changes.push(`校验规则变更`);
    if (stableJson(bf.apiSource) !== stableJson(af.apiSource)) changes.push(`接口来源变更`);
    if (stableJson(bf.computeSpec) !== stableJson(af.computeSpec)) changes.push(`计算公式变更`);

    if (changes.length) {
      result.push({
        key: af.key,
        label: af.label || af.key,
        status: 'modified',
        changes,
        before: bf,
        after: af,
      });
    }
  }

  for (const bf of beforeFields) {
    if (!afterMap.has(bf.key)) {
      result.push({
        key: bf.key,
        label: bf.label || bf.key,
        status: 'removed',
        changes: [`已移除 (${bf.type})`],
        before: bf,
      });
    }
  }

  return result;
}

function diffBlocks(beforeBlocks: PdeBlock[], afterBlocks: PdeBlock[]): BlockDiffItem[] {
  const beforeMap = new Map(beforeBlocks.map((b) => [b.id, b]));
  const afterMap = new Map(afterBlocks.map((b) => [b.id, b]));
  const result: BlockDiffItem[] = [];

  for (const ab of afterBlocks) {
    const bb = beforeMap.get(ab.id);
    if (!bb) {
      result.push({
        id: ab.id,
        title: ab.title,
        type: ab.type,
        status: 'added',
        changes: [`位置 (${ab.grid.x},${ab.grid.y}) 尺寸 ${ab.grid.w}x${ab.grid.h}`],
      });
      continue;
    }
    const changes: string[] = [];
    if (bb.title !== ab.title) changes.push(`标题: ${bb.title} → ${ab.title}`);
    if (bb.type !== ab.type) changes.push(`类型: ${bb.type} → ${ab.type}`);
    if (stableJson(bb.grid) !== stableJson(ab.grid)) {
      changes.push(
        `布局: (${bb.grid.x},${bb.grid.y} ${bb.grid.w}x${bb.grid.h}) → (${ab.grid.x},${ab.grid.y} ${ab.grid.w}x${ab.grid.h})`,
      );
    }
    if (stableJson(bb.props) !== stableJson(ab.props)) {
      changes.push('区块属性 / 绑定字段 / 按钮配置已变更');
    }
    if (changes.length) {
      result.push({ id: ab.id, title: ab.title, type: ab.type, status: 'modified', changes });
    }
  }

  for (const bb of beforeBlocks) {
    if (!afterMap.has(bb.id)) {
      result.push({
        id: bb.id,
        title: bb.title,
        type: bb.type,
        status: 'removed',
        changes: ['已删除该区块'],
      });
    }
  }

  return result;
}

function diffWorkflowNodes(beforeNodes: WorkflowNode[], afterNodes: WorkflowNode[]): WorkflowNodeDiffItem[] {
  const beforeMap = new Map(beforeNodes.map((n) => [n.id, n]));
  const afterMap = new Map(afterNodes.map((n) => [n.id, n]));
  const result: WorkflowNodeDiffItem[] = [];

  for (const an of afterNodes) {
    const bn = beforeMap.get(an.id);
    if (!bn) {
      result.push({ id: an.id, title: an.title, type: an.type, status: 'added', changes: ['新增节点'] });
      continue;
    }
    const changes: string[] = [];
    if (bn.title !== an.title) changes.push(`名称: ${bn.title} → ${an.title}`);
    if (bn.type !== an.type) changes.push(`类型: ${bn.type} → ${an.type}`);
    if (stableJson(bn.config) !== stableJson(an.config)) changes.push('节点配置变更');
    if (changes.length) {
      result.push({ id: an.id, title: an.title, type: an.type, status: 'modified', changes });
    }
  }

  for (const bn of beforeNodes) {
    if (!afterMap.has(bn.id)) {
      result.push({ id: bn.id, title: bn.title, type: bn.type, status: 'removed', changes: ['已移除节点'] });
    }
  }

  return result;
}

function diffEdges(beforeEdges: WorkflowEdge[], afterEdges: WorkflowEdge[]): { added: number; removed: number } {
  const toSig = (e: WorkflowEdge) => `${e.source}->${e.target}:${e.label || ''}`;
  const bSet = new Set(beforeEdges.map(toSig));
  const aSet = new Set(afterEdges.map(toSig));
  let added = 0;
  let removed = 0;
  for (const s of aSet) if (!bSet.has(s)) added++;
  for (const s of bSet) if (!aSet.has(s)) removed++;
  return { added, removed };
}

export function computeSchemaDiff(before: PdeSchema, after: PdeSchema): SchemaDiffResult {
  const metaPairs: Array<[keyof PdeSchema['meta'], string]> = [
    ['pageName', '页面名称'],
    ['pageKind', '页面类型'],
    ['routePath', '路由路径'],
    ['version', '版本号'],
    ['prdSummary', 'PRD 概述'],
  ];
  const metaDiffs: MetaDiffItem[] = [];
  for (const [key, label] of metaPairs) {
    const bVal = String(before.meta?.[key] ?? '');
    const aVal = String(after.meta?.[key] ?? '');
    if (bVal !== aVal) {
      metaDiffs.push({ key, label, before: bVal, after: aVal });
    }
  }

  const beforeFields = before.domainModel?.entities?.[0]?.fields || [];
  const afterFields = after.domainModel?.entities?.[0]?.fields || [];
  const fieldDiffs = diffFields(beforeFields, afterFields);

  const beforeBlocks = before.meta?.pageKind === 'screen' ? before.screenView?.blocks || [] : before.blocks || [];
  const afterBlocks = after.meta?.pageKind === 'screen' ? after.screenView?.blocks || [] : after.blocks || [];
  const blockDiffs = diffBlocks(beforeBlocks, afterBlocks);

  const workflowNodeDiffs = diffWorkflowNodes(before.workflow?.nodes || [], after.workflow?.nodes || []);
  const edgeSummary = diffEdges(before.workflow?.edges || [], after.workflow?.edges || []);

  const totalChanges =
    metaDiffs.length +
    fieldDiffs.length +
    blockDiffs.length +
    workflowNodeDiffs.length +
    edgeSummary.added +
    edgeSummary.removed;

  return { metaDiffs, fieldDiffs, blockDiffs, workflowNodeDiffs, edgeSummary, totalChanges };
}
