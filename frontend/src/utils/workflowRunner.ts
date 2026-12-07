import type { ActionButtonItem, PdeSchema, WorkflowEdge, WorkflowNode } from '../types/pde';

/**
 * 007b: 演示态审批流轻量执行器（纯函数、无副作用，禁用动态代码求值机制）。
 * - evaluateConditionExpr: 安全求值 <field> (>=|<=|>|<|==|!=) <number|string>，支持 && / || 组合。
 * - resolveNextApproval: 从指定节点沿 edges 推进，遇审批节点停（pending_）、遇 end 归档（approved）。
 * - runWorkflowAction: submit 提交 / approve 推进 / reject 退回起草态。
 * - isButtonVisibleByStatus: 按按钮 visibleWhenStatus 与当前状态判断显隐。
 */

/** true 分支出边标签特征（优先匹配，未命中回落第一条出边）。 */
const TRUE_LABEL_RE = /达标|是|通过|true/i;
/** false 分支出边标签特征（优先匹配，未命中回落第二条出边）。 */
const FALSE_LABEL_RE = /低|否|不达标|特批|false/i;
/** 单个比较项：<field> <op> <literal>（长符号在前，避免 >= 被误拆成 > 与 =）。 */
const TERM_RE = /^\s*([\w.$\u4e00-\u9fa5]+)\s*(>=|<=|==|!=|>|<)\s*(.+?)\s*$/;

/** 推进结果：status 为 pending_{节点id}（待审批）或 approved（审批归档）。 */
export interface WorkflowStepResult {
  status: string;
  nodeId: string;
  title: string;
}

/** 动作执行结果：nextStatus 写回行状态，trace 作为审批轨迹展示。 */
export interface WorkflowActionResult {
  nextStatus: string;
  nodeTitle: string;
  trace: string;
}

/** 按路径取行字段值（支持 a.b 嵌套），缺省 undefined。 */
function pickRowValue(row: Record<string, any>, field: string): any {
  return field.split('.').reduce<any>((acc, key) => (acc == null ? undefined : acc[key]), row);
}

/** 求值单个比较项：左右两侧可数字化则按数值比较，否则按字符串比较。 */
function evalCompareTerm(term: string, row: Record<string, any>): boolean {
  const m = term.match(TERM_RE);
  if (!m) return false;
  const left = pickRowValue(row, m[1]);
  const op = m[2];
  const rawRight = m[3].replace(/^['"]|['"]$/g, '');
  const leftNum = Number(left);
  const rightNum = Number(rawRight);
  const numeric =
    left !== undefined && left !== null && String(left).trim() !== '' &&
    !Number.isNaN(leftNum) && !Number.isNaN(rightNum);
  if (numeric) {
    switch (op) {
      case '>=': return leftNum >= rightNum;
      case '<=': return leftNum <= rightNum;
      case '>': return leftNum > rightNum;
      case '<': return leftNum < rightNum;
      case '==': return leftNum === rightNum;
      case '!=': return leftNum !== rightNum;
      default: return false;
    }
  }
  const l = String(left ?? '');
  switch (op) {
    case '==': return l === rawRight;
    case '!=': return l !== rawRight;
    case '>=': return l >= rawRight;
    case '<=': return l <= rawRight;
    case '>': return l > rawRight;
    case '<': return l < rawRight;
    default: return false;
  }
}

/**
 * 安全求值条件表达式（空表达式视为恒真放行）：
 * 先按 || 切分（优先级最低），组内按 && 求值，任一组全命中即返回 true。
 */
export function evaluateConditionExpr(expression: string, row: Record<string, any>): boolean {
  const expr = String(expression || '').trim();
  if (!expr) return true;
  return expr.split('||').some((group) =>
    group.split('&&').every((term) => evalCompareTerm(term.trim(), row))
  );
}

/** 依据布尔结果挑出边：命中标签优先，否则 true 取第一条、false 取第二条（缺失回落第一条）。 */
function pickEdge(edges: WorkflowEdge[], pass: boolean): WorkflowEdge | undefined {
  const labeled = edges.find((e) => (pass ? TRUE_LABEL_RE : FALSE_LABEL_RE).test(e.label || ''));
  if (labeled) return labeled;
  return pass ? edges[0] : (edges.length > 1 ? edges[1] : edges[0]);
}

/**
 * 从 fromNodeId 沿 workflow.edges 向下推进（最多 12 步防环）：
 * 遇 approval 停并返回 pending_{node.id}；遇 end 或无后续出边返回 approved 归档。
 */
export function resolveNextApproval(
  workflow: PdeSchema['workflow'] | undefined,
  fromNodeId: string,
  row: Record<string, any>,
): WorkflowStepResult {
  const nodes = workflow?.nodes || [];
  const edges = workflow?.edges || [];
  let currentId = fromNodeId;
  for (let step = 0; step < 12; step += 1) {
    const node: WorkflowNode | undefined = nodes.find((n) => n.id === currentId);
    const out = edges.filter((e) => e.source === currentId);
    if (!node || node.type === 'end' || !out.length) {
      return { status: 'approved', nodeId: currentId, title: node?.title || '审批归档' };
    }
    if (node.type === 'approval') {
      return { status: `pending_${node.id}`, nodeId: node.id, title: node.title };
    }
    const next = node.type === 'condition'
      ? pickEdge(out, evaluateConditionExpr(String(node.config?.expression ?? ''), row))
      : out[0];
    currentId = next?.target || '';
  }
  // 防环熔断：超过 12 步直接归档，避免死循环
  return { status: 'approved', nodeId: currentId, title: '审批归档' };
}

/**
 * 审批动作执行：submit 从 start 节点推进；approve 从当前 pending_<nodeId> 解析出
 * 节点后沿其后继继续推进；reject 退回 draft 起草态（trace 记录驳回意见）。
 */
export function runWorkflowAction(
  workflow: PdeSchema['workflow'] | undefined,
  action: 'submit' | 'approve' | 'reject',
  row: Record<string, any>,
  comment = '',
): WorkflowActionResult {
  if (action === 'reject') {
    const trace = comment ? `已驳回退回起草态，审批意见：${comment}` : '已驳回退回起草态，可修改后重新提交';
    return { nextStatus: 'draft', nodeTitle: '起草态', trace };
  }
  const fromStatus = String(row?.status || '');
  if (action === 'approve') {
    const m = fromStatus.match(/^pending_(.+)$/);
    if (!m) {
      return {
        nextStatus: fromStatus || 'draft',
        nodeTitle: '',
        trace: `当前状态「${fromStatus || '空'}」无待审批节点，无法执行通过`,
      };
    }
    const curNode = (workflow?.nodes || []).find((n) => n.id === m[1]);
    // 审批通过当前节点后，沿其第一条出边推进到下一环节
    const nextTarget = (workflow?.edges || []).find((e) => e.source === curNode?.id)?.target || '';
    const next = resolveNextApproval(workflow, nextTarget, row);
    const trace = `审批通过：「${fromStatus}」→「${next.status}」${comment ? `（意见：${comment}）` : ''}`;
    return { nextStatus: next.status, nodeTitle: next.title, trace };
  }
  const startNode = (workflow?.nodes || []).find((n) => n.type === 'start') || (workflow?.nodes || [])[0];
  const next = resolveNextApproval(workflow, startNode?.id || '', row);
  const trace = `提交审批：「${fromStatus || 'draft'}」→「${next.status}」（${next.title}）`;
  return { nextStatus: next.status, nodeTitle: next.title, trace };
}

/** 按钮显隐：visibleWhenStatus 为空 = 所有状态可见；否则要求包含当前状态。 */
export function isButtonVisibleByStatus(btn: ActionButtonItem, currentStatus: string): boolean {
  if (!btn.visibleWhenStatus?.length) return true;
  return btn.visibleWhenStatus.includes(currentStatus);
}
