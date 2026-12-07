/** 004c：按主表 + 已维护关系（N:1 外键参照 / 1:N 主从子表）一键生成 PdeSchema 表单页。 */
import type { EntityField, PdeBlock, PdeSchema, UiComponentType } from '../types/pde';
import type { SqlColumnDef, SqlRelationDef, SqlTableDef } from './sqlDdlParser';

/** 解析器产出的 'date-picker' 归一化为契约内的 'date'。 */
const normalizeComp = (c: string): UiComponentType => (c === 'date-picker' ? 'date' : c) as UiComponentType;

/** 单列 → EntityField：命中 N:1（源表.源字段）时升级为 relation_picker 主数据弹窗选择 + external_api 参照。 */
function toEntityField(col: SqlColumnDef, ownerTable: string, relations: SqlRelationDef[]): EntityField {
  const field: EntityField = {
    key: col.key,
    label: col.label || col.key,
    type: col.field_type,
    uiComponent: normalizeComp(col.ui_component),
    required: col.required,
  };
  const rel = relations.find(
    (r) => r.relation_type === 'N:1' && r.source_table === ownerTable && r.source_field === col.key,
  );
  if (rel) {
    // 006b: 命中 N:1 时由原 'select' 下拉升级为 relation_picker 主数据弹窗（保留 apiSource 定义）
    field.uiComponent = 'relation_picker';
    field.uiProps = {
      relationTargetTable: rel.target_table,
      relationValueField: rel.target_field || 'id',
      relationDisplayField: rel.display_field || 'name',
    };
    field.sourceType = 'external_api';
    field.apiSource = {
      method: 'GET',
      endpoint: `/api/${rel.target_table}`,
      valuePath: rel.display_field || 'name',
      trigger: 'on_load',
      dependsOn: [],
    };
  }
  return field;
}

/** 某表作为 N:1 源表时的全部外键列名集合（生成明细列时剔除）。 */
function fkKeySet(tableName: string, relations: SqlRelationDef[]): Set<string> {
  return new Set(
    relations.filter((r) => r.relation_type === 'N:1' && r.source_table === tableName).map((r) => r.source_field),
  );
}

/**
 * 按主表与关系生成完整 PdeSchema：
 * - 主页面 pageKind: 'form'，主表非主键字段绑入 2 列 FormSection；
 * - 命中 N:1 的列自动转为 external_api 下拉；
 * - 每个关联 1:N 子表在主表单下方追加 DataTable 明细区块，并将子表字段并入 entities。
 */
export function buildSchemaFromTableRelations(
  mainTable: SqlTableDef,
  allTables: SqlTableDef[],
  relations: SqlRelationDef[],
  projectCode: string,
): PdeSchema {
  const mainEntId = `ent_${mainTable.table_name}`;
  const entities: PdeSchema['domainModel']['entities'] = [
    {
      entityId: mainEntId,
      name: mainTable.table_title || mainTable.table_name,
      tableName: mainTable.table_name,
      fields: mainTable.columns.map((c) => toEntityField(c, mainTable.table_name, relations)),
    },
  ];
  const blocks: PdeBlock[] = [
    {
      id: `blk_form_${mainTable.table_name}_${Date.now().toString().slice(-4)}`,
      type: 'FormSection',
      title: '信息录入',
      grid: { x: 0, y: 0, w: 12, h: 7 },
      bindEntity: mainEntId,
      props: {
        columns: 2,
        formFields: mainTable.columns.filter((c) => !c.is_pk).map((c) => c.key),
        submitText: '提交保存',
      },
    },
  ];
  let cursorY = 7;
  for (const rel of relations.filter((r) => r.relation_type === '1:N' && r.source_table === mainTable.table_name)) {
    const sub = allTables.find((t) => t.table_name === rel.target_table);
    if (!sub) continue;
    const subEntId = `ent_${sub.table_name}`;
    entities.push({
      entityId: subEntId,
      name: sub.table_title || sub.table_name,
      tableName: sub.table_name,
      fields: sub.columns.map((c) => toEntityField(c, sub.table_name, relations)),
    });
    const fkKeys = fkKeySet(sub.table_name, relations);
    const colKeys = sub.columns.filter((c) => !fkKeys.has(c.key)).slice(0, 6).map((c) => c.key);
    blocks.push({
      id: `blk_dt_${sub.table_name}_${Date.now().toString().slice(-4)}`,
      type: 'DataTable',
      title: `子表: ${sub.table_title || sub.table_name}`,
      grid: { x: 0, y: cursorY, w: 12, h: 7 },
      bindEntity: subEntId,
      props: { columns: colKeys, pagination: true },
    });
    cursorY += 7;
  }
  const pageId = `page_gen_${mainTable.table_name}_${Date.now().toString().slice(-5)}`;
  return {
    $schema: 'pde-spec-v1',
    meta: {
      projectId: projectCode,
      pageId,
      pageName: `${mainTable.table_title || mainTable.table_name}表单`,
      pageKind: 'form',
      routePath: `/form/${mainTable.table_name}`,
      version: '1.0.0',
      prdSummary: `依据表「${mainTable.table_name}」的 N:1 外键参照与 1:N 主从子表关系自动生成的表单页。`,
    },
    domainModel: { entities },
    layout: { gridCols: 12, rowHeight: 44, gap: 12 },
    blocks,
    workflow: { workflowId: 'wf_none', name: '未启用', nodes: [], edges: [] },
    screenView: { screenId: 'scr_none', title: '未启用', canvas: { width: 1920, height: 1080, theme: 'dark-tech' }, blocks: [] },
    mockData: {},
  };
}
