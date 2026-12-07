import type { PdeSchema } from '../types/pde';
import type { ProjectDictOption } from '../api/pdeDictClient';

/**
 * 007a: 审批流 → 状态枚举推导（纯函数，无副作用）。
 * 从 flow 页 workflow 的 approval 节点推导标准状态选项：
 * draft（草稿）→ pending_{节点id}（待{节点标题}）→ approved / rejected。
 * 若 existingOptions 已存在同 value 项，保留其原有 color，实现增量同步不丢色。
 */
export function deriveWorkflowStatusOptions(
  workflow: PdeSchema['workflow'],
  existingOptions?: ProjectDictOption[],
): ProjectDictOption[] {
  // 既有选项按 value 建索引，用于增量同步时保留人工调整过的颜色
  const existing = new Map<string, ProjectDictOption>();
  for (const opt of existingOptions || []) existing.set(opt.value, opt);

  const options: ProjectDictOption[] = [];
  // 固定首项：草稿
  options.push(keepExistingColor({ value: 'draft', label: '草稿', color: 'gray' }, existing));
  // 审批节点逐个推导「待审批」中间态
  for (const node of workflow.nodes) {
    if (node.type !== 'approval') continue;
    options.push(
      keepExistingColor({ value: `pending_${node.id}`, label: `待${node.title}`, color: 'amber' }, existing),
    );
  }
  // 固定末两项：已通过 / 已驳回
  options.push(keepExistingColor({ value: 'approved', label: '已通过', color: 'green' }, existing));
  options.push(keepExistingColor({ value: 'rejected', label: '已驳回', color: 'red' }, existing));
  return options;
}

/** 同 value 项保留 existingOptions 中的原有 color，避免增量同步丢色。 */
function keepExistingColor(
  next: ProjectDictOption,
  existing: Map<string, ProjectDictOption>,
): ProjectDictOption {
  const prev = existing.get(next.value);
  return prev ? { ...next, color: prev.color } : next;
}

/** 状态字典编码：wf_status_{pageId 去 page_ 前缀后清洗非法字符}。 */
export function buildWorkflowDictCode(pageId: string): string {
  return `wf_status_${pageId.replace(/^page_/, '').replace(/[^a-zA-Z0-9_]/g, '_')}`;
}
