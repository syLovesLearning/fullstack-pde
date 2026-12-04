import type { EntityField } from '../types/pde';

/**
 * Safely evaluate simple arithmetic formulas like `contract_amount - paid_amount`
 * or `(price * qty) * 1.13` without using `eval` or `Function`.
 */
export function evaluateComputeExpression(
  expression: string,
  values: Record<string, unknown>,
  precision = 2,
): string | number {
  const expr = expression.trim();
  if (!expr) return '';

  const tokens = tokenize(expr);
  if (!tokens) return '';

  let pos = 0;

  function peek(): string | undefined {
    return tokens![pos];
  }

  function consume(): string {
    return tokens![pos++];
  }

  function parseExpr(): number {
    let left = parseTerm();
    while (peek() === '+' || peek() === '-') {
      const op = consume();
      const right = parseTerm();
      left = op === '+' ? left + right : left - right;
    }
    return left;
  }

  function parseTerm(): number {
    let left = parseFactor();
    while (peek() === '*' || peek() === '/') {
      const op = consume();
      const right = parseFactor();
      left = op === '*' ? left * right : right === 0 ? 0 : left / right;
    }
    return left;
  }

  function parseFactor(): number {
    const tok = peek();
    if (tok === undefined) return 0;
    if (tok === '(') {
      consume();
      const val = parseExpr();
      if (peek() === ')') consume();
      return val;
    }
    if (tok === '-') {
      consume();
      return -parseFactor();
    }
    if (tok === '+') {
      consume();
      return parseFactor();
    }
    consume();
    if (/^\d+(\.\d+)?$/.test(tok)) {
      return Number(tok);
    }
    const raw = values[tok];
    const num = Number(raw);
    return Number.isFinite(num) ? num : 0;
  }

  const result = parseExpr();
  if (!Number.isFinite(result)) return '';
  const factor = Math.pow(10, Math.max(0, Math.min(6, precision)));
  return Math.round(result * factor) / factor;
}

function tokenize(expr: string): string[] | null {
  const tokens: string[] = [];
  let i = 0;
  while (i < expr.length) {
    const ch = expr[i];
    if (/\s/.test(ch)) {
      i++;
      continue;
    }
    if ('+-*/()'.includes(ch)) {
      tokens.push(ch);
      i++;
      continue;
    }
    if (/\d/.test(ch)) {
      let num = '';
      while (i < expr.length && /[\d.]/.test(expr[i])) {
        num += expr[i++];
      }
      tokens.push(num);
      continue;
    }
    if (/[a-zA-Z_]/.test(ch)) {
      let ident = '';
      while (i < expr.length && /[a-zA-Z0-9_]/.test(expr[i])) {
        ident += expr[i++];
      }
      tokens.push(ident);
      continue;
    }
    return null;
  }
  return tokens;
}

export function validateFieldValue(field: EntityField | undefined, value: unknown): string | null {
  if (!field) return null;
  const strVal = value === undefined || value === null ? '' : String(value).trim();
  if (field.required && !strVal) {
    return `${field.label || field.key} 为必填项`;
  }
  if (!strVal || !field.rule) return null;

  const rule = field.rule.trim();
  const minMatch = rule.match(/min\s*[:=]\s*(-?\d+(?:\.\d+)?)/i);
  if (minMatch) {
    const num = Number(strVal);
    if (Number.isFinite(num) && num < Number(minMatch[1])) {
      return `${field.label} 不能小于 ${minMatch[1]}`;
    }
  }
  const maxMatch = rule.match(/max\s*[:=]\s*(-?\d+(?:\.\d+)?)/i);
  if (maxMatch) {
    const num = Number(strVal);
    if (Number.isFinite(num) && num > Number(maxMatch[1])) {
      return `${field.label} 不能大于 ${maxMatch[1]}`;
    }
  }
  const minLenMatch = rule.match(/minLen(?:gth)?\s*[:=]\s*(\d+)/i);
  if (minLenMatch && strVal.length < Number(minLenMatch[1])) {
    return `${field.label} 长度不能少于 ${minLenMatch[1]} 个字符`;
  }
  const maxLenMatch = rule.match(/maxLen(?:gth)?\s*[:=]\s*(\d+)/i);
  if (maxLenMatch && strVal.length > Number(maxLenMatch[1])) {
    return `${field.label} 长度不能超过 ${maxLenMatch[1]} 个字符`;
  }
  return null;
}

export function filterMockRows(
  rows: Record<string, any>[],
  filters: Record<string, string>,
): Record<string, any>[] {
  const activeEntries = Object.entries(filters)
    .map(([k, v]) => [k, String(v ?? '').trim().toLowerCase()] as const)
    .filter(([, v]) => v.length > 0);
  if (!activeEntries.length) return rows;

  return rows.filter((row) =>
    activeEntries.every(([key, query]) => {
      const cell = String(row?.[key] ?? '').toLowerCase();
      return cell.includes(query);
    }),
  );
}
