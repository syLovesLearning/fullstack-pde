import { describe, expect, it } from 'vitest';
import { applyPdeOps, validatePdeSchema } from '../src/utils/pdeOpsApplier';
import { applySelectedPatches, diffPageSchemas } from '../src/utils/schemaVersionDiff';
import { buildSchemaFromTableRelations } from '../src/utils/relationFormGenerator';
import { generateSafeIncrementalBundle } from '../src/utils/frontendExporter';
import { parseMultiSqlDdl } from '../src/utils/sqlDdlParser';
import type { EntityField, PdeBlock, PdeSchema } from '../src/types/pde';

function field(key: string, label = key): EntityField {
  return { key, label, type: 'string', required: false };
}

function block(id: string, type: PdeBlock['type'], y: number, props: Record<string, any>): PdeBlock {
  return { id, type, title: id, grid: { x: 0, y, w: 12, h: 7 }, props };
}

function makePage(fields: EntityField[], blocks: PdeBlock[]): PdeSchema {
  return {
    $schema: 'pde-spec-v1',
    meta: {
      projectId: 'proj_demo',
      pageId: 'page_order_center',
      pageName: '订单中心',
      pageKind: 'admin',
      routePath: '/orders',
      version: '1.0.0',
      prdSummary: '订单管理演示页',
    },
    domainModel: { entities: [{ entityId: 'ent_order', name: '订单', tableName: 'order_center', fields }] },
    layout: { gridCols: 12, rowHeight: 44, gap: 12 },
    blocks,
    workflow: { workflowId: 'wf_none', name: '未启用', nodes: [], edges: [] },
    screenView: { screenId: 'scr_none', title: '未启用', canvas: { width: 1920, height: 1080, theme: 'dark-tech' }, blocks: [] },
    mockData: {},
  };
}

function basePage(): PdeSchema {
  return makePage([field('quote_no', '报价单号'), field('status', '状态')], [
    block('blk_table', 'DataTable', 0, { columns: ['quote_no', 'status'], pagination: true }),
    block('blk_form', 'FormSection', 7, { formFields: ['quote_no', 'status'], submitText: '提交保存' }),
  ]);
}

describe('pdeOpsApplier', () => {
  it('add_field 追加字段契约并绑定到数据区块', () => {
    const { nextPage, highlights } = applyPdeOps(basePage(), [{ op: 'add_field', key: 'remark', label: '备注' }], '');
    expect(nextPage.domainModel.entities[0].fields.some((f) => f.key === 'remark')).toBe(true);
    expect(nextPage.blocks[0].props.columns).toContain('remark');
    expect(nextPage.blocks[1].props.formFields).toContain('remark');
    expect(highlights.fieldKeys).toContain('remark');
  });

  it('batch_add_fields 增量合并，replaceExisting 覆盖绑定', () => {
    const inc = applyPdeOps(basePage(), [{ op: 'batch_add_fields', fields: ['amount', 'customer_name'], blockIds: ['blk_table'] }], '');
    expect(inc.nextPage.blocks[0].props.columns).toEqual(['quote_no', 'status', 'amount', 'customer_name']);
    const rep = applyPdeOps(basePage(), [{ op: 'batch_add_fields', fields: ['amount'], blockIds: ['blk_table'], replaceExisting: true }], '');
    expect(rep.nextPage.blocks[0].props.columns).toEqual(['amount']);
  });

  it('add_block placement top 自动顺延既有区块 y', () => {
    const { nextPage } = applyPdeOps(basePage(), [{ op: 'add_block', blockType: 'FilterBar', title: '顶部筛选', placement: 'top' }], '');
    expect(nextPage.blocks[0].type).toBe('FilterBar');
    expect(nextPage.blocks[0].grid.y).toBe(0);
    expect(nextPage.blocks[1].grid.y).toBe(2);
    expect(nextPage.blocks[2].grid.y).toBe(9);
  });

  it('remove_field 同步清理区块字段引用', () => {
    const { nextPage } = applyPdeOps(basePage(), [{ op: 'remove_field', key: 'status' }], '');
    expect(nextPage.domainModel.entities[0].fields.some((f) => f.key === 'status')).toBe(false);
    expect(nextPage.blocks[0].props.columns).toEqual(['quote_no']);
    expect(nextPage.blocks[1].props.formFields).toEqual(['quote_no']);
  });

  it('validatePdeSchema 拦截 x + w > gridCols 越界区块', () => {
    const page = basePage();
    const cand = JSON.parse(JSON.stringify(page)) as PdeSchema;
    cand.blocks[0].grid = { x: 10, y: 0, w: 3, h: 7 };
    expect(() => validatePdeSchema(cand, page)).toThrow(/越界/);
  });
});

describe('schemaVersionDiff', () => {
  const base = basePage();
  const target = JSON.parse(JSON.stringify(base)) as PdeSchema;
  const ent = target.domainModel.entities[0];
  ent.fields[0].label = '单据编号';
  ent.fields = ent.fields.filter((f) => f.key !== 'status');
  ent.fields.push(field('amount', '金额'));

  it('diffPageSchemas 识别字段新增/修改/删除', () => {
    const report = diffPageSchemas(base, target, [base]);
    const fieldOps = report.patches.filter((p) => p.category === 'field').map((p) => `${p.op}:${p.targetKey}`);
    expect(fieldOps).toContain('patch:quote_no');
    expect(fieldOps).toContain('remove:status');
    expect(fieldOps).toContain('add:amount');
    expect(report.stats).toMatchObject({ added: 1, patched: 1, removed: 1 });
  });

  it('applySelectedPatches 仅应用勾选补丁', () => {
    const report = diffPageSchemas(base, target, [base]);
    const picked = report.patches.filter((p) => p.id === 'field:add:amount');
    const next = applySelectedPatches(base, picked);
    expect(next.domainModel.entities[0].fields.some((f) => f.key === 'amount')).toBe(true);
    expect(next.domainModel.entities[0].fields.some((f) => f.key === 'status')).toBe(true);
    expect(next.domainModel.entities[0].fields[0].label).toBe('报价单号');
  });
});

describe('sqlDdlParser & relationFormGenerator', () => {
  const ddl = [
    'CREATE TABLE customer (',
    '  id BIGSERIAL PRIMARY KEY,',
    "  name VARCHAR(128) NOT NULL COMMENT '客户名称'",
    ');',
    'CREATE TABLE sales_order (',
    '  id BIGSERIAL PRIMARY KEY,',
    '  customer_id BIGINT NOT NULL,',
    "  amount NUMERIC(18, 4) COMMENT '订单金额'",
    ');',
  ].join('\n');

  it('parseMultiSqlDdl 多表解析并推荐 *_id 候选 N:1 关系', () => {
    const { tables, suggestedRelations } = parseMultiSqlDdl(ddl);
    expect(tables.map((t) => t.table_name)).toEqual(['customer', 'sales_order']);
    expect(tables[0].columns.find((c) => c.key === 'name')?.label).toBe('客户名称');
    expect(tables[1].columns.find((c) => c.key === 'amount')?.field_type).toBe('number');
    const rel = suggestedRelations.find((r) => r.source_table === 'sales_order' && r.source_field === 'customer_id');
    expect(rel?.relation_type).toBe('N:1');
    expect(rel?.target_table).toBe('customer');
    expect(rel?.display_field).toBe('name');
  });

  it('buildSchemaFromTableRelations 生成主表单 + 1:N 子表 DataTable', () => {
    const { tables, suggestedRelations } = parseMultiSqlDdl(ddl);
    const main = tables.find((t) => t.table_name === 'sales_order')!;
    const orderItem = {
      table_name: 'order_item',
      table_title: '订单明细',
      columns: [
        { key: 'order_id', label: '订单ID', sql_type: 'BIGINT', field_type: 'number', ui_component: 'number', required: true, is_pk: false },
        { key: 'item_name', label: '品名', sql_type: 'VARCHAR(128)', field_type: 'string', ui_component: 'input', required: false, is_pk: false },
      ],
    };
    const relations = [
      ...suggestedRelations,
      { id: 'rel_item_order', source_table: 'order_item', target_table: 'sales_order', relation_type: 'N:1' as const, source_field: 'order_id', target_field: 'id', display_field: '' },
      { id: 'rel_order_items', source_table: 'sales_order', target_table: 'order_item', relation_type: '1:N' as const, source_field: 'id', target_field: 'order_id', display_field: 'item_name' },
    ];
    const schema = buildSchemaFromTableRelations(main, [...tables, orderItem], relations, 'proj_demo');
    expect(schema.meta.pageKind).toBe('form');
    expect(schema.blocks[0].type).toBe('FormSection');
    expect(schema.blocks[0].props.formFields).toContain('customer_id');
    expect(schema.domainModel.entities.length).toBe(2);
    const dt = schema.blocks.find((b) => b.type === 'DataTable');
    expect(dt?.title).toContain('订单明细');
    expect(dt?.props.columns).toEqual(['item_name']);
  });
});

describe('frontendExporter & backendExporter', () => {
  it('generateSafeIncrementalBundle 安全文件与逻辑桩分离', () => {
    const { safeFiles, logicStubs } = generateSafeIncrementalBundle([basePage()]);
    const keys = Object.keys(safeFiles);
    expect(keys).toContain('src/views/order_center/order_center.generated.vue');
    expect(keys).toContain('backend/src/api/generated/order_center_controller.py');
    const stubKeys = Object.keys(logicStubs);
    expect(stubKeys).toContain('_logic_stubs/order_center/order_center.logic.ts');
    expect(stubKeys).toContain('_service_stubs/order_center_service.py');
    expect(keys.some((k) => k.endsWith('.logic.ts'))).toBe(false);
  });

  it('generateSafeIncrementalBundle 兼容 Form 区块数值型 props.columns', () => {
    const page = basePage();
    page.blocks.push({ id: 'blk_form', type: 'Form', title: '详情表单', grid: { x: 0, y: 1, w: 12, h: 4 }, props: { columns: 2, formFields: ['title'] } } as any);
    const { safeFiles } = generateSafeIncrementalBundle([page]);
    expect(Object.keys(safeFiles)).toContain('src/views/order_center/order_center.generated.vue');
  });
});
