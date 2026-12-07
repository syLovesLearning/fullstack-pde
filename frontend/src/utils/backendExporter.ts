import type { ActionButtonItem, EntityField, PdeSchema } from '../types/pde';
import type { GeneratedFileMap } from './frontendExporter';
import { buildRelationDdlSql, buildRelationRepoMethods, buildRelationSchemaFields } from './backendRelationExporter';
import type { ProjectSqlModels } from './backendRelationExporter';
import type { ProjectDictItem } from '../api/pdeDictClient';
import { buildExcelDictCoerceSnippet, buildExcelDictMapsPython } from './excelDictHelper';
import { buildBackendPermissionHelperPy } from './permissionExporter';

export function toEntitySlug(page: PdeSchema): string {
  const rawTable = page.domainModel?.entities?.[0]?.tableName || page.meta.pageId || 'entity';
  let s = String(rawTable)
    .replace(/^tbl_|^t_|^pde_/, '')
    .replace(/[^a-zA-Z0-9_]/g, '_')
    .replace(/_{2,}/g, '_')
    .replace(/^_|_$/g, '')
    .toLowerCase();
  if (!s) s = 'biz_entity';
  if (/^[0-9]/.test(s)) s = `e_${s}`;
  return s;
}

export function toTableName(page: PdeSchema): string {
  const raw = page.domainModel?.entities?.[0]?.tableName;
  if (raw && /^[a-zA-Z_][a-zA-Z0-9_]*$/.test(raw)) return raw;
  return `biz_${toEntitySlug(page)}`;
}

export function toClassName(slug: string): string {
  return slug
    .split('_')
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join('');
}

function isArrayComponent(f: EntityField): boolean {
  const c = f.uiComponent;
  return (
    f.type === 'array' ||
    c === 'multi_select' ||
    c === 'checkbox' ||
    c === 'cascader' ||
    c === 'daterange' ||
    c === 'datetimerange' ||
    c === 'upload'
  );
}

function pgColumnType(f: EntityField): string {
  if (isArrayComponent(f)) return 'JSONB';
  if (f.type === 'decimal' || f.type === 'number' || f.uiComponent === 'number' || f.uiComponent === 'slider' || f.uiComponent === 'rate') return 'NUMERIC(18, 4)';
  if (f.uiComponent === 'switch' || f.type === 'boolean') return 'BOOLEAN';
  if (f.uiComponent === 'datetime' || f.type === 'datetime' || f.type === 'timestamp') return 'TIMESTAMPTZ';
  if (f.type === 'date') return 'DATE';
  return 'VARCHAR(255)';
}

function pyTypeOfField(f: EntityField): string {
  if (isArrayComponent(f)) return 'list[Any]';
  if (f.type === 'decimal' || f.type === 'number' || f.uiComponent === 'number' || f.uiComponent === 'slider' || f.uiComponent === 'rate') return 'float';
  if (f.uiComponent === 'switch' || f.type === 'boolean') return 'bool';
  return 'str';
}

function tsTypeOfField(f: EntityField): string {
  if (isArrayComponent(f)) return 'any[]';
  if (f.type === 'decimal' || f.type === 'number' || f.uiComponent === 'number' || f.uiComponent === 'slider' || f.uiComponent === 'rate') return 'number';
  if (f.uiComponent === 'switch' || f.type === 'boolean') return 'boolean';
  return 'string';
}

function safePyIdentifier(key: string): string {
  const cleaned = String(key || 'field').replace(/[^a-zA-Z0-9_]/g, '_');
  if (!cleaned) return 'field_val';
  return /^[0-9]/.test(cleaned) ? `f_${cleaned}` : cleaned;
}

function sqlLiteral(val: any, f: EntityField): string {
  if (val === null || val === undefined) return 'NULL';
  if (isArrayComponent(f)) {
    const arr = Array.isArray(val) ? val : [val];
    return `'${JSON.stringify(arr).replace(/'/g, "''")}'::jsonb`;
  }
  if (f.uiComponent === 'switch' || f.type === 'boolean') {
    return val ? 'TRUE' : 'FALSE';
  }
  if (f.type === 'decimal' || f.type === 'number' || f.uiComponent === 'number' || f.uiComponent === 'slider' || f.uiComponent === 'rate') {
    const n = Number(val);
    return Number.isFinite(n) ? String(n) : '0';
  }
  return `'${String(val).replace(/'/g, "''")}'`;
}

function buildSeedSampleValue(f: EntityField, idx: number): any {
  const c = f.uiComponent;
  const opts = f.uiProps?.options;
  if (isArrayComponent(f)) {
    if (c === 'daterange') return [`2026-11-0${idx}`, `2026-11-1${idx}`];
    if (c === 'datetimerange') return [`2026-11-0${idx} 09:00:00`, `2026-11-0${idx} 18:00:00`];
    if (opts && opts.length) return [opts[idx % opts.length].value];
    return [`选项${idx}`];
  }
  if (c === 'switch' || f.type === 'boolean') return idx % 2 === 1;
  if (f.type === 'decimal' || f.type === 'number' || c === 'number' || c === 'slider' || c === 'rate') {
    const min = typeof f.uiProps?.min === 'number' ? f.uiProps.min : 10;
    const step = typeof f.uiProps?.step === 'number' && f.uiProps.step > 0 ? f.uiProps.step : 10;
    return Number((min + idx * step).toFixed(2));
  }
  if (c === 'datetime' || f.type === 'datetime' || f.type === 'timestamp') {
    return `2026-11-1${idx} 10:30:00+08:00`;
  }
  if (c === 'date' || f.type === 'date') {
    return `2026-11-1${idx}`;
  }
  if (c === 'time') return `09:3${idx}:00`;
  if (c === 'color') return idx % 2 === 0 ? '#2563EB' : '#10B981';
  if (opts && opts.length) return String(opts[idx % opts.length].value);
  return `${f.label || f.key}_基础数据${idx}`;
}

export function generateBackendPageFiles(page: PdeSchema, relatedPages?: PdeSchema[], sqlModels?: ProjectSqlModels, projectDicts?: ProjectDictItem[]): {
  slug: string;
  className: string;
  apiPrefix: string;
  frontendApiFile: string;
  controllerFile: string;
  serviceStubPath: string;
  safeFiles: GeneratedFileMap;
  serviceStubs: GeneratedFileMap;
} {
  const slug = toEntitySlug(page);
  const cls = toClassName(slug);
  const tableName = toTableName(page);
  // 005c: 多表关系产物（无 sqlModels 或当前表无关联时均为空串，输出与原版 100% 兼容）
  const relDdl = buildRelationDdlSql(tableName, sqlModels);
  const relSchemaFields = buildRelationSchemaFields(tableName, sqlModels);
  const relRepoMethods = buildRelationRepoMethods(tableName, sqlModels);
  const groupPages = relatedPages && relatedPages.length ? relatedPages : [page];

  const uniqueCols: Array<{ col: string; field: EntityField }> = [];
  const seenCols = new Set<string>(['id', 'created_at', 'updated_at', 'is_deleted']);
  for (const gp of groupPages) {
    const flds: EntityField[] = gp.domainModel?.entities?.[0]?.fields || [];
    for (const f of flds) {
      const col = safePyIdentifier(f.key);
      if (!seenCols.has(col)) {
        seenCols.add(col);
        uniqueCols.push({ col, field: f });
      }
    }
  }

  // 008b2: RBAC 权限接入 —— 仅当页面或字段存在 permissions 配置时注入权限守卫（无权限时输出与原版 100% 兼容）
  const hasPagePerm = Boolean(page.meta.permissions?.allowRoles?.length || page.meta.permissions?.allowGroups?.length);
  const hasFieldPerm = uniqueCols.some(({ field }) => Boolean(field.permissions && (field.permissions.readGroups?.length || field.permissions.writeGroups?.length)));
  const permHelperPy = hasPagePerm || hasFieldPerm ? buildBackendPermissionHelperPy(page) : '';
  const routerDepsArg = permHelperPy && hasPagePerm ? ', dependencies=[Depends(_require_page_access)]' : '';
  const listReturnPy = permHelperPy
    ? `    result = await svc.list_page(filters=filters, limit=limit, offset=offset)
    result["list"] = [_filter_sensitive_fields(r, _header_role(request), _header_groups(request)) for r in result.get("list", [])]
    return result`
    : '    return await svc.list_page(filters=filters, limit=limit, offset=offset)';
  const detailSigPy = permHelperPy ? 'request: Request, ' : '';
  const detailReturnPy = permHelperPy
    ? '    return _filter_sensitive_fields(row, _header_role(request), _header_groups(request))'
    : '    return row';

  const colDefs = uniqueCols.map(({ col, field }) => {
    const sqlType = pgColumnType(field);
    const notNull = field.required ? ' NOT NULL' : '';
    return `  ${col} ${sqlType}${notNull}`;
  });
  const indexes = uniqueCols
    .filter(({ field }) => field.searchable)
    .map(({ col }) => `CREATE INDEX IF NOT EXISTS idx_${tableName}_${col} ON ${tableName} (${col});`)
    .join('\n');

  const sqlContent = `-- AUTO-GENERATED BY PDE. DO NOT EDIT MANUALLY.
CREATE TABLE IF NOT EXISTS ${tableName} (
  id BIGSERIAL PRIMARY KEY,
${colDefs.length ? colDefs.join(',\n') + ',\n' : ''}  is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
${indexes ? '\n' + indexes + '\n' : ''}${relDdl ? '\n' + relDdl + '\n' : ''}`;

  // Generate idempotent SQL seed file (`backend/scripts/generated/<slug>_seed.sql`) with 6 initial records
  const mockRowsRaw = (Object.values(page.mockData || {})[0] || []) as Record<string, any>[];
  const seedSelects: string[] = [];
  if (uniqueCols.length) {
    const colNamesSql = uniqueCols.map((c) => c.col).join(', ');
    for (let i = 1; i <= 6; i++) {
      const srcRow = mockRowsRaw[i - 1] || {};
      const valsSql = uniqueCols
        .map(({ col, field }) => {
          const rawVal = srcRow[field.key] !== undefined && srcRow[field.key] !== null ? srcRow[field.key] : buildSeedSampleValue(field, i);
          return sqlLiteral(rawVal, field);
        })
        .join(', ');
      seedSelects.push(`INSERT INTO ${tableName} (${colNamesSql})
SELECT ${valsSql}
WHERE NOT EXISTS (SELECT 1 FROM ${tableName} WHERE is_deleted = FALSE LIMIT 1 OFFSET ${i - 1});`);
    }
  }
  const seedSqlContent = `-- AUTO-GENERATED SEED DATA BY PDE. DO NOT EDIT MANUALLY.\n${seedSelects.join('\n\n')}\n`;

  const createFields = uniqueCols
    .filter(({ field }) => !(field.sourceType === 'computed' && field.computeSpec?.readonly !== false) && !(field.sourceType === 'external_api' && field.apiSource?.readonly !== false))
    .map(({ col, field }) => `    ${col}: ${pyTypeOfField(field)} | None = None`);

  const updateFields = uniqueCols
    .filter(({ field }) => !(field.sourceType === 'computed' && field.computeSpec?.readonly !== false) && !(field.sourceType === 'external_api' && field.apiSource?.readonly !== false) && !field.editableOnCreateOnly)
    .map(({ col, field }) => `    ${col}: ${pyTypeOfField(field)} | None = None`);

  const outFields = uniqueCols.map(({ col, field }) => `    ${col}: ${pyTypeOfField(field)} | None = None`);

  if (relSchemaFields) {
    // 1:N 子表列表字段注入 Create / Out（items_<子表>: list[dict[str, Any]] | None = None）
    const relLines = relSchemaFields.split('\n');
    createFields.push(...relLines);
    outFields.push(...relLines);
  }

  const schemaPy = `# AUTO-GENERATED BY PDE. DO NOT EDIT MANUALLY.
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict


class ${cls}Create(BaseModel):
    model_config = ConfigDict(extra="ignore")
${createFields.length ? createFields.join('\n') : '    pass'}


class ${cls}Update(BaseModel):
    model_config = ConfigDict(extra="ignore")
${updateFields.length ? updateFields.join('\n') : '    pass'}


class ${cls}Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int | str
${outFields.join('\n')}
    created_at: datetime | str | None = None
    updated_at: datetime | str | None = None


class ${cls}PageResponse(BaseModel):
    list: list[dict[str, Any]]
    total: int
`;

  const allowedColsList = uniqueCols.map((x) => `"${x.col}"`).join(', ');
  const repoPy = `# AUTO-GENERATED BY PDE. DO NOT EDIT MANUALLY.
import json
from typing import Any
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

ALLOWED_COLUMNS = {${allowedColsList}}


def _normalize_db_values(data: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in data.items():
        if k not in ALLOWED_COLUMNS:
            continue
        out[k] = json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
    return out


class ${cls}Repository:
    def __init__(self, pool: AsyncConnectionPool) -> None:
        self.pool = pool

    async def list_items(self, filters: dict[str, Any] | None = None, limit: int = 50, offset: int = 0) -> tuple[list[dict[str, Any]], int]:
        where = ["is_deleted = FALSE"]
        params: list[Any] = []
        for k, v in (filters or {}).items():
            if k in ALLOWED_COLUMNS and v is not None and str(v).strip() != "":
                where.append(f"CAST({k} AS TEXT) ILIKE %s")
                params.append(f"%{v}%")
        where_sql = " AND ".join(where)
        async with self.pool.connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(f"SELECT COUNT(*) AS cnt FROM ${tableName} WHERE {where_sql}", params)
                row_cnt = await cur.fetchone()
                total = int(row_cnt["cnt"]) if row_cnt else 0
                await cur.execute(
                    f"SELECT * FROM ${tableName} WHERE {where_sql} ORDER BY id DESC LIMIT %s OFFSET %s",
                    [*params, limit, offset],
                )
                rows = await cur.fetchall()
                return list(rows), total

    async def list_all(self) -> list[dict[str, Any]]:
        async with self.pool.connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(f"SELECT * FROM ${tableName} WHERE is_deleted = FALSE ORDER BY id ASC")
                return list(await cur.fetchall())

    async def get_by_id(self, item_id: int) -> dict[str, Any] | None:
        async with self.pool.connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(f"SELECT * FROM ${tableName} WHERE id = %s AND is_deleted = FALSE", (item_id,))
                return await cur.fetchone()

    async def create_item(self, data: dict[str, Any]) -> dict[str, Any]:
        filtered = _normalize_db_values(data)
        cols = list(filtered.keys())
        vals = [filtered[c] for c in cols]
        placeholders = ", ".join(["%s"] * len(cols))
        col_sql = f"({', '.join(cols)})" if cols else "DEFAULT"
        val_sql = f"VALUES ({placeholders})" if cols else "DEFAULT VALUES"
        async with self.pool.connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    f"INSERT INTO ${tableName} {col_sql} {val_sql} RETURNING *",
                    vals,
                )
                created = await cur.fetchone()
                await conn.commit()
                return dict(created or {})

    async def update_item(self, item_id: int, data: dict[str, Any]) -> dict[str, Any] | None:
        filtered = _normalize_db_values(data)
        if not filtered:
            return await self.get_by_id(item_id)
        sets = ", ".join([f"{k} = %s" for k in filtered.keys()])
        vals = [*filtered.values(), item_id]
        async with self.pool.connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    f"UPDATE ${tableName} SET {sets}, updated_at = NOW() WHERE id = %s AND is_deleted = FALSE RETURNING *",
                    vals,
                )
                updated = await cur.fetchone()
                await conn.commit()
                return dict(updated) if updated else None

    async def soft_delete(self, item_id: int) -> bool:
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    f"UPDATE ${tableName} SET is_deleted = TRUE, updated_at = NOW() WHERE id = %s AND is_deleted = FALSE",
                    (item_id,),
                )
                await conn.commit()
                return cur.rowcount > 0
${relRepoMethods ? '\n' + relRepoMethods + '\n' : ''}`;

  // Generate dedicated Excel Template / Full Export / Validated Upsert Import helper module (`backend/src/services/generated/<slug>_excel.py`)
  const fieldMetaLines = uniqueCols
    .map(({ col, field }) => {
      const fType = isArrayComponent(field)
        ? 'array'
        : field.type === 'decimal' || field.type === 'number' || field.uiComponent === 'number' || field.uiComponent === 'slider' || field.uiComponent === 'rate'
          ? 'number'
          : field.uiComponent === 'switch' || field.type === 'boolean'
            ? 'boolean'
            : field.uiComponent === 'datetime' || field.type === 'datetime'
              ? 'datetime'
              : field.uiComponent === 'date' || field.type === 'date'
                ? 'date'
                : 'string';
      const sampleVal = JSON.stringify(buildSeedSampleValue(field, 1));
      return `    {"key": "${col}", "label": ${JSON.stringify(field.label || col)}, "type": "${fType}", "required": ${field.required ? 'True' : 'False'}, "sample": ${sampleVal}, "dict_code": ${JSON.stringify(field.dictCode || '')}},`;
    })
    .join('\n');

  // 006c1: 项目字典转译接入 —— 未绑定字典时映射常量为空 dict，生成的 {slug}_excel.py 与原版行为 100% 兼容
  const dictMapsPy = buildExcelDictMapsPython(uniqueCols.map((x) => x.field), projectDicts);
  const dictCoercePy = buildExcelDictCoerceSnippet();

  const excelPy = `# AUTO-GENERATED EXCEL IMPORT/EXPORT ENGINE BY PDE. DO NOT EDIT MANUALLY.
import csv
import io
import json
from datetime import date, datetime
from typing import Any
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from src.repositories.generated.${slug}_repo import ${cls}Repository

FIELD_SPECS: list[dict[str, Any]] = [
${fieldMetaLines}
]

# 006c1: 项目字典 value<->label 双向映射（未绑定字典时为空 dict，行为与原版完全一致）
${dictMapsPy}


${dictCoercePy}
def _dict_hint(spec: dict[str, Any]) -> str:
    opts = DICT_VALUE_TO_LABEL.get(str(spec.get("dict_code") or "").strip(), {})
    return f" | 可选:{'、'.join(opts.values())}" if opts else ""


def _coerce_cell_value(raw: Any, spec: dict[str, Any]) -> tuple[Any, str | None]:
    if raw is None or (isinstance(raw, str) and raw.strip() == ""):
        if spec["required"]:
            return None, f"必填字段「{spec['label']}」不能为空"
        return None, None
    # 006c1: 项目字典转译（中文 label / 原 value 均可，统一映射为 value；非法返回精确错误提示）
    if spec.get("dict_code"):
        coerced, dict_err = _coerce_dict_value(raw, spec)
        if dict_err:
            return None, dict_err
        raw = coerced
    ftype = spec["type"]
    if ftype == "number":
        try:
            return float(raw), None
        except Exception:
            return None, f"字段「{spec['label']}」必须是数字，当前值: {raw}"
    if ftype == "boolean":
        if isinstance(raw, bool):
            return raw, None
        s = str(raw).strip().lower()
        if s in {"1", "true", "yes", "y", "是", "启用", "真"}:
            return True, None
        if s in {"0", "false", "no", "n", "否", "禁用", "假"}:
            return False, None
        return None, f"字段「{spec['label']}」必须是布尔值(是/否或true/false)，当前值: {raw}"
    if ftype in {"date", "datetime"}:
        if isinstance(raw, datetime):
            return raw.strftime("%Y-%m-%d %H:%M:%S" if ftype == "datetime" else "%Y-%m-%d"), None
        if isinstance(raw, date):
            return raw.strftime("%Y-%m-%d"), None
        return str(raw).strip(), None
    if ftype == "array":
        if isinstance(raw, list):
            return raw, None
        s = str(raw).strip()
        if s.startswith("["):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    return parsed, None
            except Exception:
                pass
        return [x.strip() for x in s.split(",") if x.strip()], None
    return str(raw).strip(), None


def build_excel_bytes(rows: list[dict[str, Any]], is_template: bool = False) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "导入模板" if is_template else "全量导出数据"

    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    hint_fill = PatternFill(start_color="EFF6FF", end_color="EFF6FF", fill_type="solid")
    hint_font = Font(color="1D4ED8", size=10)

    headers = ["主键ID (id｜留空自动生成，填写则按ID更新)"] + [f"{f['label']} ({f['key']})" for f in FIELD_SPECS]
    hints = ["系统主键：新增留空 / 更新填原ID"] + [
        f"{'必填' if f['required'] else '选填'} | 类型:{f['type']}{_dict_hint(f)}" for f in FIELD_SPECS
    ]
    ws.append(headers)
    ws.append(hints)

    for col_idx in range(1, len(headers) + 1):
        c1 = ws.cell(row=1, column=col_idx)
        c1.fill = header_fill
        c1.font = header_font
        c1.alignment = Alignment(horizontal="center", vertical="center")
        c2 = ws.cell(row=2, column=col_idx)
        c2.fill = hint_fill
        c2.font = hint_font
        ws.column_dimensions[c1.column_letter].width = max(18, len(headers[col_idx - 1]) + 4)

    if is_template:
        sample_row = [""] + [
            json.dumps(f["sample"], ensure_ascii=False) if isinstance(f["sample"], (list, dict)) else f["sample"]
            for f in FIELD_SPECS
        ]
        ws.append(sample_row)
    else:
        for r in rows:
            vals = [r.get("id", "")]
            for f in FIELD_SPECS:
                v = r.get(f["key"])
                v = _format_dict_export(v, f)
                if isinstance(v, (list, dict)):
                    v = json.dumps(v, ensure_ascii=False)
                elif isinstance(v, (datetime, date)):
                    v = v.isoformat()
                vals.append("" if v is None else v)
            ws.append(vals)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


async def import_excel_rows(file_bytes: bytes, filename: str, repo: ${cls}Repository) -> dict[str, Any]:
    raw_rows: list[list[Any]] = []
    if filename.lower().endswith(".csv"):
        text = file_bytes.decode("utf-8-sig", errors="replace")
        raw_rows = list(csv.reader(io.StringIO(text)))
    else:
        wb = load_workbook(io.BytesIO(file_bytes), data_only=True)
        ws = wb.active
        raw_rows = [list(r) for r in ws.iter_rows(values_only=True)]

    if not raw_rows:
        return {"total_rows": 0, "inserted": 0, "updated": 0, "generated_ids": [], "errors": [{"row": 0, "message": "文件内容为空"}]}

    # Parse column mapping from row 1 ('中文名 (field_key)' or direct 'field_key')
    header_cells = [str(c or "").strip() for c in raw_rows[0]]
    col_map: dict[int, str] = {}
    spec_by_key = {f["key"]: f for f in FIELD_SPECS}
    for idx, h in enumerate(header_cells):
        if idx == 0 and ("id" in h.lower() or "主键" in h):
            col_map[idx] = "id"
            continue
        if "(" in h and h.endswith(")"):
            k = h[h.rfind("(") + 1 : -1].strip()
            if k in spec_by_key:
                col_map[idx] = k
                continue
        if h in spec_by_key:
            col_map[idx] = h

    # Skip row 2 if it is the generated type-hint row
    start_row_idx = 1
    if len(raw_rows) > 1 and any("类型:" in str(x or "") or "系统主键" in str(x or "") for x in raw_rows[1]):
        start_row_idx = 2

    inserted = 0
    updated = 0
    generated_ids: list[int | str] = []
    errors: list[dict[str, Any]] = []
    total_rows = 0

    for r_idx in range(start_row_idx, len(raw_rows)):
        row_vals = raw_rows[r_idx]
        if not any(v is not None and str(v).strip() != "" for v in row_vals):
            continue
        total_rows += 1
        excel_row_num = r_idx + 1
        raw_id = None
        payload: dict[str, Any] = {}
        row_has_err = False

        for c_idx, key in col_map.items():
            cell_val = row_vals[c_idx] if c_idx < len(row_vals) else None
            if key == "id":
                if cell_val is not None and str(cell_val).strip() != "":
                    raw_id = str(cell_val).strip()
                continue
            spec = spec_by_key[key]
            coerced, err = _coerce_cell_value(cell_val, spec)
            if err:
                errors.append({"row": excel_row_num, "field": key, "message": err})
                row_has_err = True
            elif coerced is not None:
                payload[key] = coerced

        if row_has_err:
            continue

        if raw_id is not None:
            try:
                num_id = int(float(raw_id))
            except Exception:
                errors.append({"row": excel_row_num, "field": "id", "message": f"主键 ID 格式无效: {raw_id}"})
                continue
            existing = await repo.get_by_id(num_id)
            if not existing:
                errors.append({"row": excel_row_num, "field": "id", "message": f"未找到主键 ID={num_id} 的有效记录，无法更新"})
                continue
            await repo.update_item(num_id, payload)
            updated += 1
        else:
            created = await repo.create_item(payload)
            inserted += 1
            if created.get("id") is not None:
                generated_ids.append(created["id"])

    return {
        "total_rows": total_rows,
        "inserted": inserted,
        "updated": updated,
        "generated_ids": generated_ids,
        "errors": errors,
    }
`;

  const hooks = new Set<string>();
  for (const gp of groupPages) {
    for (const blk of gp.blocks || []) {
      for (const btn of (blk.props?.buttons || []) as ActionButtonItem[]) {
        if (btn.actionConfig?.actionType === 'hook' && btn.actionConfig.onClickHook) {
          hooks.add(btn.actionConfig.onClickHook.replace(/[^a-zA-Z0-9_]/g, '_'));
        }
      }
      for (const act of (blk.props?.rowActions || []) as ActionButtonItem[]) {
        if (act.actionConfig?.actionType === 'hook' && act.actionConfig.onClickHook) {
          hooks.add(act.actionConfig.onClickHook.replace(/[^a-zA-Z0-9_]/g, '_'));
        }
      }
    }
  }

  const hookMethodsInBase = Array.from(hooks)
    .map(
      (h) => `    async def ${h}(self, payload: dict[str, Any], user: dict[str, Any] | None = None) -> dict[str, Any]:
        """默认钩子占位，请在子类 ${cls}Service (${slug}_service.py) 中重写复杂业务逻辑"""
        return {"ok": True, "hook": "${h}", "data": payload}`
    )
    .join('\n\n');

  const baseServicePy = `# AUTO-GENERATED BY PDE. DO NOT EDIT MANUALLY.
from typing import Any
from src.repositories.generated.${slug}_repo import ${cls}Repository


class Base${cls}Service:
    def __init__(self, repo: ${cls}Repository) -> None:
        self.repo = repo

    async def before_create(self, data: dict[str, Any], user: dict[str, Any] | None = None) -> dict[str, Any]:
        return data

    async def before_update(self, item_id: int, data: dict[str, Any], user: dict[str, Any] | None = None) -> dict[str, Any]:
        return data

    async def list_page(self, filters: dict[str, Any] | None = None, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        items, total = await self.repo.list_items(filters=filters, limit=limit, offset=offset)
        return {"list": items, "total": total}

    async def detail(self, item_id: int) -> dict[str, Any] | None:
        return await self.repo.get_by_id(item_id)

    async def create(self, payload: dict[str, Any], user: dict[str, Any] | None = None) -> dict[str, Any]:
        prepared = await self.before_create(payload, user)
        return await self.repo.create_item(prepared)

    async def update(self, item_id: int, payload: dict[str, Any], user: dict[str, Any] | None = None) -> dict[str, Any] | None:
        prepared = await self.before_update(item_id, payload, user)
        return await self.repo.update_item(item_id, prepared)

    async def remove(self, item_id: int) -> bool:
        return await self.repo.soft_delete(item_id)
${hookMethodsInBase ? '\n' + hookMethodsInBase + '\n' : ''}`;

  const apiPrefix = `/api/${slug}`;
  const hookRoutes = Array.from(hooks)
    .map(
      (h) => `

@router.post("/hooks/${h}")
async def run_${h}(body: dict[str, Any], svc: ${cls}Service = Depends(get_service)) -> dict[str, Any]:
    return await svc.${h}(body)`
    )
    .join('');

  const controllerPy = `# AUTO-GENERATED BY PDE. DO NOT EDIT MANUALLY.
# 围绕实体 ${tableName} 提供完整：列表查询 / 表单查看详情 / 表单新增 / 表单修改 / Excel模板导出 / 全量导出 / 校验导入
import os
from typing import Any
from urllib.parse import quote
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import Response
from src.infra.postgres import get_db_pool
from src.repositories.generated.${slug}_repo import ${cls}Repository
from src.schemas.generated.${slug}_schema import ${cls}Create, ${cls}Update
from src.services.${slug}_service import ${cls}Service
from src.services.generated.${slug}_excel import build_excel_bytes, import_excel_rows
${permHelperPy ? '\n' + permHelperPy + '\n' : ''}
router = APIRouter(prefix="${apiPrefix}", tags=["${page.meta.pageName}"]${routerDepsArg})


def get_service() -> ${cls}Service:
    return ${cls}Service(${cls}Repository(get_db_pool()))


@router.get("")
async def list_${slug}(request: Request, limit: int = 50, offset: int = 0, svc: ${cls}Service = Depends(get_service)) -> dict[str, Any]:
    """分页条件查询列表"""
    filters = {k: v for k, v in request.query_params.items() if k not in {"limit", "offset"}}
${listReturnPy}


@router.post("/seed")
async def seed_${slug}(svc: ${cls}Service = Depends(get_service)) -> dict[str, Any]:
    """一键初始化基础测试数据"""
    seed_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../scripts/generated/${slug}_seed.sql"))
    if not os.path.isfile(seed_path):
        raise HTTPException(status_code=404, detail="种子脚本不存在")
    with open(seed_path, "r", encoding="utf-8") as fp:
        sql_txt = fp.read().strip()
    if sql_txt:
        async with svc.repo.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql_txt)
            await conn.commit()
    return await svc.list_page(limit=50, offset=0)


@router.get("/excel/template")
async def download_${slug}_excel_template() -> Response:
    """导出 Excel 导入模板（含字段说明与示例行，主键留空表示导入时自动生成）"""
    content = build_excel_bytes([], is_template=True)
    fname = quote("${page.meta.pageName}_导入模板.xlsx")
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{fname}"},
    )


@router.get("/excel/export")
async def export_${slug}_excel_all(svc: ${cls}Service = Depends(get_service)) -> Response:
    """导出全部业务数据到 Excel（包含主键 ID，修改后重新导入可按 ID 自动更新）"""
    rows = await svc.repo.list_all()
    content = build_excel_bytes(rows, is_template=False)
    fname = quote("${page.meta.pageName}_全量数据.xlsx")
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{fname}"},
    )


@router.post("/excel/import")
async def import_${slug}_excel(file: UploadFile = File(...), svc: ${cls}Service = Depends(get_service)) -> dict[str, Any]:
    """Excel 导入：校验数据类型与必填项；无 ID 自动新增并生成主键，有 ID 按主键更新"""
    raw = await file.read()
    return await import_excel_rows(raw, file.filename or "import.xlsx", svc.repo)


@router.get("/detail/{item_id}")
@router.get("/{item_id}")
async def get_${slug}_detail(${detailSigPy}item_id: int, svc: ${cls}Service = Depends(get_service)) -> dict[str, Any]:
    """表单查看 / 编辑初始化：按主键查询单条完整详情"""
    row = await svc.detail(item_id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
${detailReturnPy}


@router.post("/create")
@router.post("")
async def create_${slug}(body: ${cls}Create, svc: ${cls}Service = Depends(get_service)) -> dict[str, Any]:
    """表单新增提交"""
    return await svc.create(body.model_dump(exclude_unset=True))


@router.put("/update/{item_id}")
@router.put("/{item_id}")
async def update_${slug}(item_id: int, body: ${cls}Update, svc: ${cls}Service = Depends(get_service)) -> dict[str, Any]:
    """表单修改保存"""
    row = await svc.update(item_id, body.model_dump(exclude_unset=True))
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    return row


@router.delete("/{item_id}")
async def delete_${slug}(item_id: int, svc: ${cls}Service = Depends(get_service)) -> dict[str, bool]:
    """软删除记录"""
    ok = await svc.remove(item_id)
    if not ok:
        raise HTTPException(status_code=404, detail="记录不存在")
    return {"deleted": True}${hookRoutes}
`;

  const tsFields = uniqueCols
    .map(({ col, field }) => `  ${col}?: ${tsTypeOfField(field)} | null;`)
    .join('\n');

  const frontendApiTs = `// AUTO-GENERATED BY PDE. DO NOT EDIT MANUALLY.
// 围绕表单的查看详情、新增提交、修改保存、列表查询与 Excel 导入导出标准前端接口封装
import { pdeHttpRequest } from '@/pde-runtime/httpAdapter';

export interface ${cls}DTO {
  id?: number | string;
${tsFields}
  created_at?: string;
  updated_at?: string;
}

export const ${slug}Api = {
  /** 列表条件查询 */
  list(params?: Record<string, any>) {
    return pdeHttpRequest<{ list: ${cls}DTO[]; total: number }>({
      method: 'GET',
      url: '${apiPrefix}',
      params,
    });
  },
  /** 初始化基础数据 */
  seed() {
    return pdeHttpRequest<{ list: ${cls}DTO[]; total: number }>({
      method: 'POST',
      url: '${apiPrefix}/seed',
    });
  },
  /** 表单查看 / 编辑回填详情 */
  detail(id: number | string) {
    return pdeHttpRequest<${cls}DTO>({
      method: 'GET',
      url: \`${apiPrefix}/detail/\${id}\`,
    });
  },
  /** 表单新增接口 */
  create(data: Partial<${cls}DTO>) {
    return pdeHttpRequest<${cls}DTO>({
      method: 'POST',
      url: '${apiPrefix}/create',
      data,
    });
  },
  /** 表单修改接口 */
  update(id: number | string, data: Partial<${cls}DTO>) {
    return pdeHttpRequest<${cls}DTO>({
      method: 'PUT',
      url: \`${apiPrefix}/update/\${id}\`,
      data,
    });
  },
  /** 删除记录 */
  remove(id: number | string) {
    return pdeHttpRequest<{ deleted: boolean }>({
      method: 'DELETE',
      url: \`${apiPrefix}/\${id}\`,
    });
  },
  templateUrl: '${apiPrefix}/excel/template',
  exportUrl: '${apiPrefix}/excel/export',
  importUrl: '${apiPrefix}/excel/import',
};
`;

  const serviceStubPy = `# 业务服务层隔离区：仅首次初始化生成，后续 PDE 同步【永不覆盖】此文件！
# 请在此编写复杂事务、多表/跨系统调用、业务状态机与自定义钩子逻辑。
from typing import Any
from src.services.generated.base_${slug}_service import Base${cls}Service


class ${cls}Service(Base${cls}Service):
    async def before_create(self, data: dict[str, Any], user: dict[str, Any] | None = None) -> dict[str, Any]:
        return data

    async def before_update(self, item_id: int, data: dict[str, Any], user: dict[str, Any] | None = None) -> dict[str, Any]:
        return data
`;

  const serviceStubPath = `_service_stubs/${slug}_service.py`;
  const frontendApiFile = `src/api/generated/${slug}.api.ts`;
  const controllerFile = `backend/src/api/generated/${slug}_controller.py`;

  return {
    slug,
    className: cls,
    apiPrefix,
    frontendApiFile,
    controllerFile,
    serviceStubPath,
    safeFiles: {
      [frontendApiFile]: frontendApiTs,
      [`backend/scripts/generated/${slug}.sql`]: sqlContent,
      [`backend/scripts/generated/${slug}_seed.sql`]: seedSqlContent,
      [`backend/src/schemas/generated/${slug}_schema.py`]: schemaPy,
      [`backend/src/repositories/generated/${slug}_repo.py`]: repoPy,
      [`backend/src/services/generated/${slug}_excel.py`]: excelPy,
      [controllerFile]: controllerPy,
      [`backend/src/services/generated/base_${slug}_service.py`]: baseServicePy,
    },
    serviceStubs: {
      [serviceStubPath]: serviceStubPy,
    },
  };
}

// 005c: 两参重载保留既有契约形态；006c1: 三参重载/实现追加可选末尾参数 projectDicts（缺省时输出与原版 100% 兼容）
export function generateBackendProjectBundle(pages: PdeSchema[], sqlModels?: ProjectSqlModels): {
  safeFiles: GeneratedFileMap;
  serviceStubs: GeneratedFileMap;
};
export function generateBackendProjectBundle(pages: PdeSchema[], sqlModels?: ProjectSqlModels, projectDicts?: ProjectDictItem[]): {
  safeFiles: GeneratedFileMap;
  serviceStubs: GeneratedFileMap;
};
export function generateBackendProjectBundle(pages: PdeSchema[], sqlModels?: ProjectSqlModels, projectDicts?: ProjectDictItem[]): {
  safeFiles: GeneratedFileMap;
  serviceStubs: GeneratedFileMap;
} {
  const safeFiles: GeneratedFileMap = {};
  const serviceStubs: GeneratedFileMap = {};
  const imports: string[] = [];
  const includes: string[] = [];

  const grouped = new Map<string, PdeSchema[]>();
  for (const p of pages) {
    const slug = toEntitySlug(p);
    const list = grouped.get(slug) || [];
    list.push(p);
    grouped.set(slug, list);
  }

  for (const [, groupPages] of grouped.entries()) {
    const primary = groupPages.find((p) => !p.meta.parentPageId) || groupPages[0];
    const res = generateBackendPageFiles(primary, groupPages, sqlModels, projectDicts);
    Object.assign(safeFiles, res.safeFiles);
    Object.assign(serviceStubs, res.serviceStubs);
    imports.push(`from src.api.generated.${res.slug}_controller import router as ${res.slug}_router`);
    includes.push(`generated_api_router.include_router(${res.slug}_router)`);
  }

  safeFiles['backend/src/api/generated_router.py'] = `# AUTO-GENERATED BY PDE. DO NOT EDIT MANUALLY.
from fastapi import APIRouter
${imports.join('\n')}

generated_api_router = APIRouter()
${includes.join('\n')}
`;

  return { safeFiles, serviceStubs };
}
