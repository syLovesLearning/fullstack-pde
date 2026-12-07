import type { EntityField, PdeBlock } from '../types/pde';

/** 006a2: 子表行内公式与主表聚合计算辅助（纯函数实现，全程不使用 eval 与 Function）。 */

function roundTo(val: number, precision: number): number {
  const factor = Math.pow(10, Math.max(0, Math.min(6, precision)));
  return Math.round(val * factor) / factor;
}

function tokenizeExpr(expr: string): string[] | null {
  const tokens: string[] = [];
  let i = 0;
  while (i < expr.length) {
    const ch = expr[i];
    if (/\s/.test(ch)) { i++; continue; }
    if ('+-*/()'.includes(ch)) { tokens.push(ch); i++; continue; }
    if (/[0-9a-zA-Z_]/.test(ch)) {
      let word = '';
      while (i < expr.length && /[0-9a-zA-Z_.]/.test(expr[i])) word += expr[i++];
      tokens.push(word);
      continue;
    }
    return null;
  }
  return tokens;
}

/** 四则运算递归下降求值：数字直取，其余标识符按 0 兜底（聚合与 row. 前缀均已预先替换为数值） */
function evalArithmetic(expr: string): number {
  const tokens = tokenizeExpr(expr);
  if (!tokens || !tokens.length) return 0;
  let pos = 0;
  const peek = () => tokens[pos];
  const parseFactor = (): number => {
    if (peek() === '(') { pos++; const v = parseSum(); if (peek() === ')') pos++; return v; }
    if (peek() === '-' || peek() === '+') { const op = tokens[pos++]; const v = parseFactor(); return op === '-' ? -v : v; }
    if (pos >= tokens.length) return 0;
    const tok = tokens[pos++];
    return /^[0-9]/.test(tok) ? Number(tok) || 0 : 0;
  };
  const parseProduct = (): number => {
    let left = parseFactor();
    while (peek() === '*' || peek() === '/') {
      const op = tokens![pos++];
      const right = parseFactor();
      left = op === '*' ? left * right : right === 0 ? 0 : left / right;
    }
    return left;
  };
  function parseSum(): number {
    let left = parseProduct();
    while (peek() === '+' || peek() === '-') {
      const op = tokens![pos++];
      const right = parseProduct();
      left = op === '+' ? left + right : left - right;
    }
    return left;
  }
  return parseSum();
}

const AGG_FN_RE = /(SUM|AVG|COUNT)\s*\(\s*([a-zA-Z_][a-zA-Z0-9_]*)(?:\s*\.\s*([a-zA-Z_][a-zA-Z0-9_]*))?\s*\)/g;

/** 读取单个聚合：空数组或缺失数组一律安全返回 0 */
function readAggregate(fn: string, arrKey: string, fieldKey: string | undefined, formState: Record<string, any>): number {
  const arr = formState?.[arrKey];
  if (!Array.isArray(arr) || !arr.length) return 0;
  if (fn === 'COUNT') return arr.length;
  const nums = arr.map((r) => Number(fieldKey ? r?.[fieldKey] : r)).filter((n) => Number.isFinite(n));
  const sum = nums.reduce((a, b) => a + b, 0);
  return fn === 'AVG' && nums.length ? sum / nums.length : sum;
}

/** 主表聚合表达式：先替换 SUM/COUNT/AVG 为数值再做四则运算；非聚合表达式返回 undefined */
export function evaluateAggregateExpression(
  expr: string, formState: Record<string, any>, precision = 2
): number | undefined {
  const raw = String(expr || '').trim();
  if (!raw || !/\b(SUM|COUNT|AVG)\s*\(/.test(raw)) return undefined;
  const replaced = raw.replace(AGG_FN_RE, (_m, fn: string, arrKey: string, fieldKey?: string) =>
    String(readAggregate(fn, arrKey, fieldKey, formState))
  );
  const val = evalArithmetic(replaced);
  return Number.isFinite(val) ? roundTo(val, precision) : undefined;
}

/** 子表 computed 列（表达式含 row. 前缀）逐行重算，按列 precision 保留小数 */
export function recomputeSubtableRows(rows: Record<string, any>[], subFields: EntityField[]): void {
  if (!Array.isArray(rows) || !Array.isArray(subFields)) return;
  const computedCols = subFields.filter(
    (f) => f.sourceType === 'computed' && /\brow\s*\./.test(f.computeSpec?.expression || '')
  );
  if (!computedCols.length) return;
  for (const row of rows) {
    if (!row || typeof row !== 'object') continue;
    for (const f of computedCols) {
      const expr = String(f.computeSpec?.expression || '').replace(/\brow\s*\.\s*([a-zA-Z_][a-zA-Z0-9_]*)/g, (_m, k: string) => String(Number(row[k]) || 0));
      const val = evalArithmetic(expr);
      if (Number.isFinite(val)) row[f.key] = roundTo(val, f.computeSpec?.precision ?? 2);
    }
  }
}

function escHtml(raw: any): string {
  return String(raw ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function safeProp(key: string): string {
  return /^[a-zA-Z_$][a-zA-Z0-9_$]*$/.test(key) ? `.${key}` : `[${JSON.stringify(key)}]`;
}

function renderCellControl(colKey: string, f: EntityField | undefined, rowVar: string): string {
  if (f?.sourceType === 'computed') return `<span>{{ ${rowVar}${safeProp(colKey)} }}</span>`;
  const model = `v-model="${rowVar}${safeProp(colKey)}"`;
  const ro = `:disabled="ctx.mode === 'view'"`;
  const re = `@change="ctx.recomputeAll()"`;
  const comp = f?.uiComponent || (f?.type === 'decimal' || f?.type === 'number' ? 'number' : f?.type === 'date' ? 'date' : 'input');
  if (comp === 'number') {
    const prec = f?.uiProps?.precision;
    const precAttr = prec !== undefined ? ` :precision="${prec}"` : '';
    return `<el-input-number ${model} controls-position="right"${precAttr} style="width: 100%" ${ro} ${re} />`;
  }
  if (comp === 'select' || comp === 'multi_select') {
    const optTags = (f?.uiProps?.options || [])
      .map((o) => `<el-option label="${escHtml(o.label)}" :value="${JSON.stringify(o.value).replace(/"/g, "'")}" />`)
      .join('\n              ');
    const body = optTags ? `\n              ${optTags}\n            ` : '';
    return `<el-select ${model} clearable filterable ${ro} ${re}>${body}</el-select>`;
  }
  if (comp === 'date') {
    return `<el-date-picker ${model} type="date" value-format="${escHtml(f?.uiProps?.valueFormat || 'YYYY-MM-DD')}" clearable ${ro} ${re} />`;
  }
  return `<el-input ${model} clearable ${ro} ${re} />`;
}

/** 生成 Element Plus 行内可编辑子表区块（新增行 / 各列控件 / 删除列 / view 只读） */
export function renderEditableSubTableVue(blk: PdeBlock, fieldMap: Map<string, EntityField>): string {
  const subKey: string = blk.props?.subFieldKey || 'items';
  const cols: string[] = blk.props?.columns || [];
  const allowAdd = blk.props?.allowAdd !== false;
  const allowDelete = blk.props?.allowDelete !== false;
  const rowsExpr = `ctx.formState${safeProp(subKey)}`;
  const addRowLiteral = JSON.stringify(Object.fromEntries(cols.map((c) => [c, fieldMap.get(c)?.uiComponent === 'number' || fieldMap.get(c)?.type === 'decimal' ? 0 : '']))).replace(/"/g, "'");
  const cellCols = cols
    .map((c) => {
      const f = fieldMap.get(c);
      return `        <el-table-column prop="${escHtml(c)}" label="${escHtml(f?.label || c)}" min-width="140">
          <template #default="{ row }">
            ${renderCellControl(c, f, 'row')}
          </template>
        </el-table-column>`;
    })
    .join('\n');
  const delCol = allowDelete
    ? `        <el-table-column label="操作" width="76">
          <template #default="{ $index }">
            <el-button v-if="ctx.mode !== 'view'" link type="danger" @click="${rowsExpr}.splice($index, 1); ctx.recomputeAll()">删除</el-button>
          </template>
        </el-table-column>`
    : '';
  const addBtn = allowAdd
    ? `      <div v-if="ctx.mode !== 'view'" style="margin-top: 8px;">
        <el-button size="small" type="primary" plain @click="${rowsExpr}.push(${addRowLiteral}); ctx.recomputeAll()">+ 新增行</el-button>
      </div>
`
    : '';
  return `    <!-- [EditableSubTable] ${escHtml(blk.title)} -->
    <el-card shadow="never" class="pde-block-card">
      <template #header><span>${escHtml(blk.title)}</span></template>
      <el-table :data="${rowsExpr}" border size="small">
${cellCols}
${delCol}
      </el-table>
${addBtn}    </el-card>`;
}
