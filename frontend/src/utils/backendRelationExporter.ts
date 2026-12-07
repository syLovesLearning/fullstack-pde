/** 005c：将 004 项目级 SQL 多表关系穿透到导出的 FastAPI 后端代码（1:N 事务写入 / N:1 LEFT JOIN 联查）。 */
import type { SqlRelationDef, SqlTableDef } from './sqlDdlParser';

export interface ProjectSqlModels {
  tables: SqlTableDef[];
  relations: SqlRelationDef[];
}

/** 归一化子表挂载：childTable.childFk 外键指向当前表 parentKey（displayField 用于 N:1 回显）。 */
interface ChildRef {
  childTable: string;
  childFk: string;
  parentKey: string;
  displayField: string;
}

/** 归一化父表联查：当前表外键列 fkField 指向 parentTable.parentKey。 */
interface ParentRef {
  fkField: string;
  parentTable: string;
  parentKey: string;
  displayField: string;
}

/** 兼容 1:N / N:1 两种录入方向：统一解析出“以 tableName 为父表”的子表挂载。 */
function childOf(tableName: string, r: SqlRelationDef): ChildRef | null {
  if (r.relation_type === '1:N' && r.source_table === tableName) {
    return { childTable: r.target_table, childFk: r.target_field, parentKey: r.source_field, displayField: r.display_field };
  }
  if (r.relation_type === 'N:1' && r.target_table === tableName) {
    return { childTable: r.source_table, childFk: r.source_field, parentKey: r.target_field, displayField: r.display_field };
  }
  return null;
}

/** 兼容 1:N / N:1 两种录入方向：统一解析出“以 tableName 为子表”的父表联查。 */
function parentOf(tableName: string, r: SqlRelationDef): ParentRef | null {
  if (r.relation_type === 'N:1' && r.source_table === tableName) {
    return { fkField: r.source_field, parentTable: r.target_table, parentKey: r.target_field, displayField: r.display_field };
  }
  if (r.relation_type === '1:N' && r.target_table === tableName) {
    return { fkField: r.target_field, parentTable: r.source_table, parentKey: r.source_field, displayField: r.display_field };
  }
  return null;
}

/** 汇总某张表的关系：oneToMany=以该表为父表；manyToOne=以该表为子表（无 sqlModels 时均返回空数组）。 */
export function collectTableRelations(
  tableName: string,
  sqlModels?: ProjectSqlModels
): { oneToMany: SqlRelationDef[]; manyToOne: SqlRelationDef[] } {
  const oneToMany: SqlRelationDef[] = [];
  const manyToOne: SqlRelationDef[] = [];
  for (const r of sqlModels?.relations || []) {
    if (r.relation_type === '1:1') continue;
    if (childOf(tableName, r)) oneToMany.push(r);
    else if (parentOf(tableName, r)) manyToOne.push(r);
  }
  return { oneToMany, manyToOne };
}

/** 1:N 子表外键索引：CREATE INDEX IF NOT EXISTS idx_<target>_<target_field> ON <target> (<target_field>); */
export function buildRelationDdlSql(tableName: string, sqlModels?: ProjectSqlModels): string {
  const lines: string[] = [];
  for (const r of collectTableRelations(tableName, sqlModels).oneToMany) {
    const c = childOf(tableName, r);
    if (!c) continue;
    lines.push(`-- 1:N 外键索引：${tableName}.${c.parentKey} <- ${c.childTable}.${c.childFk}`);
    lines.push(`CREATE INDEX IF NOT EXISTS idx_${c.childTable}_${c.childFk} ON ${c.childTable} (${c.childFk});`);
  }
  return lines.join('\n');
}

/** 1:N 子表列表 Pydantic 字段：items_<target_table>: list[dict[str, Any]] | None = None */
export function buildRelationSchemaFields(tableName: string, sqlModels?: ProjectSqlModels): string {
  return collectTableRelations(tableName, sqlModels)
    .oneToMany.map((r) => childOf(tableName, r))
    .filter((c): c is ChildRef => Boolean(c))
    .map((c) => `    items_${c.childTable}: list[dict[str, Any]] | None = None`)
    .join('\n');
}

/** 生成追加到 <slug>_repo.py 类体内的关系方法（N:1 LEFT JOIN 联查 / 1:N 同事务写入）。 */
export function buildRelationRepoMethods(tableName: string, sqlModels?: ProjectSqlModels): string {
  const { oneToMany, manyToOne } = collectTableRelations(tableName, sqlModels);
  const children = oneToMany.map((r) => childOf(tableName, r)).filter((c): c is ChildRef => Boolean(c));
  const parents = manyToOne.map((r) => parentOf(tableName, r)).filter((p): p is ParentRef => Boolean(p));
  const parts: string[] = [];

  if (parents.length) {
    const joinSql = parents
      .map((p) => `LEFT JOIN ${p.parentTable} ON ${tableName}.${p.fkField} = ${p.parentTable}.${p.parentKey}`)
      .join(' ');
    const refSel = parents
      .filter((p) => p.displayField)
      .map((p) => `, ${p.parentTable}.${p.displayField} AS ref_${p.parentTable}_${p.displayField}`)
      .join('');
    parts.push(`    async def list_items_with_refs(self, filters: dict[str, Any] | None = None, limit: int = 50, offset: int = 0) -> tuple[list[dict[str, Any]], int]:
        """N:1 关联查询：LEFT JOIN 父表并选取 display_field 展示字段。"""
        where = ["t.is_deleted = FALSE"]
        params: list[Any] = []
        for k, v in (filters or {}).items():
            if k in ALLOWED_COLUMNS and v is not None and str(v).strip() != "":
                where.append(f"CAST(t.{k} AS TEXT) ILIKE %s")
                params.append(f"%{v}%")
        where_sql = " AND ".join(where)
        async with self.pool.connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    f"SELECT COUNT(*) AS cnt FROM ${tableName} t ${joinSql} WHERE {where_sql}",
                    params,
                )
                row_cnt = await cur.fetchone()
                total = int(row_cnt["cnt"]) if row_cnt else 0
                await cur.execute(
                    f"SELECT t.*${refSel} FROM ${tableName} t ${joinSql} WHERE {where_sql} ORDER BY t.id DESC LIMIT %s OFFSET %s",
                    [*params, limit, offset],
                )
                rows = await cur.fetchall()
                return list(rows), total`);
  }

  if (children.length) {
    const childConst = children
      .map((c) => `("${c.childTable}", "${c.childFk}", "items_${c.childTable}")`)
      .join(', ');
    parts.push(`    async def get_detail_with_children(self, item_id: int) -> dict[str, Any] | None:
        """1:N 详情：主表记录 + 子表记录挂载到 items_<子表> 字段。"""
        children = [${childConst}]
        async with self.pool.connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(f"SELECT * FROM ${tableName} WHERE id = %s AND is_deleted = FALSE", (item_id,))
                main = await cur.fetchone()
                if not main:
                    return None
                detail = dict(main)
                for child_table, child_fk, items_key in children:
                    await cur.execute(
                        f"SELECT * FROM {child_table} WHERE {child_fk} = %s AND is_deleted = FALSE ORDER BY id ASC",
                        (item_id,),
                    )
                    detail[items_key] = list(await cur.fetchall())
                return detail`);
    parts.push(`    async def create_with_children(self, data: dict[str, Any]) -> dict[str, Any]:
        """1:N 事务写入：主表与子表记录在同一事务内落库（async with conn.transaction()）。"""
        children = [${childConst}]
        child_payloads = {c[2]: data.pop(c[2], []) or [] for c in children}
        async with self.pool.connection() as conn:
            async with conn.transaction():
                async with conn.cursor(row_factory=dict_row) as cur:
                    filtered = _normalize_db_values(data)
                    cols = list(filtered.keys())
                    vals = [filtered[c] for c in cols]
                    placeholders = ", ".join(["%s"] * len(cols))
                    col_sql = f"({', '.join(cols)})" if cols else "DEFAULT"
                    val_sql = f"VALUES ({placeholders})" if cols else "DEFAULT VALUES"
                    await cur.execute(f"INSERT INTO ${tableName} {col_sql} {val_sql} RETURNING *", vals)
                    created = dict(await cur.fetchone() or {})
                    parent_id = created.get("id")
                    for child_table, child_fk, items_key in children:
                        for row in child_payloads.get(items_key) or []:
                            row = dict(row)
                            row[child_fk] = parent_id
                            rcols = list(row.keys())
                            rvals = [row[c] for c in rcols]
                            rph = ", ".join(["%s"] * len(rcols))
                            await cur.execute(f"INSERT INTO {child_table} ({', '.join(rcols)}) VALUES ({rph})", rvals)
                    return created`);
  }

  return parts.join('\n\n');
}
