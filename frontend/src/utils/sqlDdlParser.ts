/** 多表 CREATE TABLE DDL 解析（对齐 004a 后端 SqlTableDef / SqlRelationDef 契约）。 */

export interface SqlColumnDef { key: string; label: string; sql_type: string; field_type: string; ui_component: string; required: boolean; is_pk: boolean; }
export interface SqlTableDef { table_name: string; table_title: string; columns: SqlColumnDef[]; }
export interface SqlRelationDef { id: string; source_table: string; target_table: string; relation_type: '1:N' | 'N:1' | '1:1'; source_field: string; target_field: string; display_field: string; }

const SKIP_KEYS = ['primary', 'unique', 'key', 'index', 'constraint', 'foreign', 'check'];

/** 按括号深度切分顶层分隔符（列定义 / SQL 语句）。 */
function splitTop(text: string, sep: string): string[] {
  const out: string[] = [];
  let depth = 0;
  let cur = '';
  for (const ch of text) {
    if (ch === '(') depth += 1;
    else if (ch === ')') depth = Math.max(0, depth - 1);
    if (ch === sep && depth === 0) { out.push(cur); cur = ''; } else { cur += ch; }
  }
  if (cur.trim()) out.push(cur);
  return out;
}

function pickType(sqlType: string): { field_type: string; ui_component: string } {
  const t = sqlType.toUpperCase();
  if (/TINYINT|BOOL/.test(t)) return { field_type: 'boolean', ui_component: 'switch' };
  if (/INT|DECIMAL|NUMERIC|FLOAT|DOUBLE/.test(t)) return { field_type: 'number', ui_component: 'number' };
  if (/DATETIME|TIMESTAMP|DATE/.test(t)) return { field_type: 'date', ui_component: 'date-picker' };
  if (/TEXT/.test(t)) return { field_type: 'text', ui_component: 'textarea' };
  return { field_type: 'string', ui_component: 'input' };
}

const commentOf = (frag: string) => frag.match(/COMMENT\s+'([^']*)'/i)?.[1] || '';
const pkOf = (t?: SqlTableDef) => t?.columns.find((c) => c.is_pk)?.key || 'id';
const dispOf = (t?: SqlTableDef) => t?.columns.find((c) => /name|title/i.test(c.key) && !c.is_pk)?.key || '';

/** 解析多段 CREATE TABLE：输出表结构列表，并按 REFERENCES / *_id 列名推荐候选 N:1 关系。 */
export function parseMultiSqlDdl(sqlText: string): { tables: SqlTableDef[]; suggestedRelations: SqlRelationDef[] } {
  const tables: SqlTableDef[] = [];
  const suggestedRelations: SqlRelationDef[] = [];
  const addRel = (srcTable: string, srcField: string, tgtTable: string, tgtField: string, display = '') => {
    suggestedRelations.push({
      id: `rel_${srcTable}_${srcField}_${suggestedRelations.length + 1}`,
      source_table: srcTable,
      target_table: tgtTable,
      relation_type: 'N:1',
      source_field: srcField,
      target_field: tgtField,
      display_field: display,
    });
  };
  const clean = sqlText.replace(/--.*$/gm, '').replace(/\/\*[\s\S]*?\*\//g, '');
  for (const stmt of splitTop(clean, ';')) {
    const head = stmt.match(/CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`"[]?(\w+)[`"\]]?/i);
    const start = stmt.indexOf('(');
    if (!head || start === -1) continue;
    let depth = 0;
    let end = -1;
    for (let i = start; i < stmt.length; i += 1) {
      if (stmt[i] === '(') depth += 1;
      else if (stmt[i] === ')') { depth -= 1; if (depth === 0) { end = i; break; } }
    }
    if (end === -1) continue;
    const body = stmt.slice(start + 1, end);
    const tableTitle = stmt.slice(end).match(/COMMENT\s*=?\s*'([^']*)'/i)?.[1] || '';
    const pkSet = new Set<string>();
    for (const frag of splitTop(body, ',')) {
      const pkM = frag.match(/PRIMARY\s+KEY\s*\(\s*[`"[]?(\w+)[`"\]]?/i);
      if (pkM) pkSet.add(pkM[1]);
    }
    const columns: SqlColumnDef[] = [];
    for (const frag of splitTop(body, ',')) {
      const colM = frag.trim().match(/^[`"[]?(\w+)[`"\]]?\s+([A-Za-z]+(?:\s*\([^)]*\))?)/);
      const cfk = frag.match(/FOREIGN\s+KEY\s*\(\s*[`"[]?(\w+)[`"\]]?\s*\)\s*REFERENCES\s+[`"[]?(\w+)[`"\]]?\s*(?:\(\s*[`"[]?(\w+)[`"\]]?\s*\))?/i);
      if (cfk) { addRel(head[1], cfk[1], cfk[2], cfk[3] || 'id'); continue; }
      if (!colM || SKIP_KEYS.includes(colM[1].toLowerCase())) continue;
      const isPk = pkSet.has(colM[1]) || /PRIMARY\s+KEY/i.test(frag);
      const sqlType = (colM[2] || 'VARCHAR(64)').trim();
      const picked = pickType(sqlType);
      columns.push({
        key: colM[1],
        label: commentOf(frag) || colM[1],
        sql_type: sqlType,
        field_type: picked.field_type,
        ui_component: picked.ui_component,
        required: /NOT\s+NULL/i.test(frag) || isPk,
        is_pk: isPk,
      });
      const refM = frag.match(/REFERENCES\s+[`"[]?(\w+)[`"\]]?\s*(?:\(\s*[`"[]?(\w+)[`"\]]?\s*\))?/i);
      if (refM) addRel(head[1], colM[1], refM[1], refM[2] || 'id');
    }
    tables.push({ table_name: head[1], table_title: tableTitle, columns });
  }
  // *_id 列名兜底：在已解析表集合内按 `x_id → 表 x / *_x` 匹配目标表，推荐候选 N:1 关系。
  for (const t of tables) {
    for (const c of t.columns) {
      if (c.is_pk || !/_id$/i.test(c.key)) continue;
      const base = c.key.replace(/_id$/i, '');
      if (base === t.table_name) continue;
      const target = tables.find((o) => o.table_name === base || o.table_name.endsWith(`_${base}`) || base.endsWith(`_${o.table_name}`));
      if (!target || target.table_name === t.table_name) continue;
      if (suggestedRelations.some((r) => r.source_table === t.table_name && r.source_field === c.key)) continue;
      addRel(t.table_name, c.key, target.table_name, pkOf(target), dispOf(target));
    }
  }
  return { tables, suggestedRelations };
}
