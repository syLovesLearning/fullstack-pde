import type { PdeSchema } from '../types/pde';

const baseEntity = {
  entityId: 'ent_quote_order',
  name: 'BomQuoteOrder',
  tableName: 'bom_quote_orders',
  fields: [
    {
      key: 'quote_no', label: '报价单号', type: 'string', required: true, searchable: true,
      interaction: '支持输入检索，新建时自动生成单号', sourceType: 'user_input' as const, statusState: 'confirmed' as const, statusNote: '已确认'
    },
    {
      key: 'customer_name', label: '客户名称', type: 'string', required: true, searchable: true,
      interaction: '下拉搜索客户主数据并联动带出等级', sourceType: 'external_api' as const, externalSourceDesc: 'GET /api/crm/customers', statusState: 'pending_api' as const, statusNote: '待补接口'
    },
    {
      key: 'total_amount', label: '总金额(元)', type: 'decimal', required: true,
      interaction: '由明细行汇总，支持微调', sourceType: 'computed' as const, externalSourceDesc: 'BOM 成本汇总', statusState: 'confirmed' as const, statusNote: '已确认'
    },
    {
      key: 'gross_margin', label: '毛利率', type: 'decimal', rule: '>= 0.15', required: true,
      interaction: '低于 0.15 时触发特批提示', sourceType: 'pending_confirm' as const, externalSourceDesc: '需确认税费口径', statusState: 'pending_confirm' as const, statusNote: '等待确认'
    },
    {
      key: 'status', label: '审批状态', type: 'enum', required: true, searchable: true,
      interaction: '随审批流状态机流转', sourceType: 'external_api' as const, externalSourceDesc: '流程引擎回调', statusState: 'confirmed' as const, statusNote: '已确认'
    }
  ]
};

const baseMock = {
  ent_quote_order: [
    { quote_no: 'QT-202611-001', customer_name: '华东智能装备', total_amount: 486000, gross_margin: 0.215, status: '待主管审批' },
    { quote_no: 'QT-202611-002', customer_name: '浙南精密制造', total_amount: 920000, gross_margin: 0.128, status: '待总监特批' }
  ]
};

export const defaultPages: PdeSchema[] = [
  {
    $schema: 'pde-spec-v1',
    meta: { projectId: 'proj_bom_quote_suite', pageId: 'page_quote_list', pageName: '报价单审批工作台', pageKind: 'admin', routePath: '/quote/list', version: '1.5.0', prdSummary: '中后台列表与审批工作台。' },
    domainModel: { entities: [structuredClone(baseEntity)] },
    layout: { gridCols: 12, rowHeight: 44, gap: 12 },
    blocks: [
      { id: 'blk_btn_01', type: 'ButtonBar', title: '动作栏', grid: { x: 0, y: 0, w: 12, h: 2 }, bindEntity: 'ent_quote_order', props: { align: 'left', buttons: [{ id: 'b1', label: '查询报价', variant: 'primary', interaction: '刷新列表', targetApi: 'GET /api/bom/quotes', confirmRequired: false }, { id: 'b2', label: '新建报价', variant: 'default', interaction: '跳转新建页', targetApi: 'POST /api/bom/quotes', confirmRequired: false }] } },
      { id: 'blk_table_02', type: 'DataTable', title: '报价单列表', grid: { x: 0, y: 2, w: 8, h: 7 }, bindEntity: 'ent_quote_order', props: { columns: ['quote_no', 'customer_name', 'total_amount', 'gross_margin', 'status'], pagination: true } },
      { id: 'blk_detail_03', type: 'DetailCard', title: '审批详情', grid: { x: 8, y: 2, w: 4, h: 7 }, bindEntity: 'ent_quote_order', props: { displayFields: ['quote_no', 'customer_name', 'gross_margin'], alertRule: 'gross_margin < 0.15' } }
    ],
    workflow: { workflowId: 'wf_none', name: '未启用', nodes: [], edges: [] },
    screenView: { screenId: 'scr_none', title: '未启用', canvas: { width: 1920, height: 1080, theme: 'dark-tech' }, blocks: [] },
    mockData: structuredClone(baseMock)
  },
  {
    $schema: 'pde-spec-v1',
    meta: { projectId: 'proj_bom_quote_suite', pageId: 'page_quote_form', parentPageId: 'page_quote_list', pageName: '新建报价单表单页', pageKind: 'form', routePath: '/quote/create', version: '1.0.0', prdSummary: '标准表单录入页面（报价单审批工作台的子页面）。' },
    domainModel: { entities: [structuredClone(baseEntity)] },
    layout: { gridCols: 12, rowHeight: 44, gap: 12 },
    blocks: [
      { id: 'blk_step_01', type: 'StepFlow', title: '填报向导', grid: { x: 0, y: 0, w: 12, h: 2 }, props: { steps: ['基础信息', '毛利校验', '提交审批'], currentStep: 0 } },
      { id: 'blk_form_02', type: 'FormSection', title: '报价表单', grid: { x: 0, y: 2, w: 12, h: 7 }, bindEntity: 'ent_quote_order', props: { columns: 2, formFields: ['quote_no', 'customer_name', 'total_amount', 'gross_margin'], submitText: '提交保存' } }
    ],
    workflow: { workflowId: 'wf_none', name: '未启用', nodes: [], edges: [] },
    screenView: { screenId: 'scr_none', title: '未启用', canvas: { width: 1920, height: 1080, theme: 'dark-tech' }, blocks: [] },
    mockData: structuredClone(baseMock)
  },
  {
    $schema: 'pde-spec-v1',
    meta: { projectId: 'proj_bom_quote_suite', pageId: 'page_quote_flow', pageName: '报价分级审批流', pageKind: 'flow', routePath: '/quote/flow', version: '1.0.0', prdSummary: '毛利率红线分流审批流编排。' },
    domainModel: { entities: [structuredClone(baseEntity)] },
    layout: { gridCols: 12, rowHeight: 44, gap: 12 },
    blocks: [],
    workflow: {
      workflowId: 'wf_quote_approval_v1', name: 'BOM 报价分级审批流',
      nodes: [
        { id: 'wf_start', type: 'start', title: '提交报价单', position: { x: 40, y: 140 }, config: {} },
        { id: 'wf_check', type: 'condition', title: '毛利率 >= 15%?', position: { x: 240, y: 140 }, config: { expression: 'gross_margin >= 0.15' } },
        { id: 'wf_mgr', type: 'approval', title: '部门主管审批', position: { x: 480, y: 50 }, config: { role: 'sales_manager' } },
        { id: 'wf_dir', type: 'approval', title: '总监特批', position: { x: 480, y: 230 }, config: { role: 'director' } },
        { id: 'wf_end', type: 'end', title: '审批归档', position: { x: 720, y: 140 }, config: {} }
      ],
      edges: [
        { id: 'e1', source: 'wf_start', target: 'wf_check', label: '' },
        { id: 'e2', source: 'wf_check', target: 'wf_mgr', label: '达标' },
        { id: 'e3', source: 'wf_check', target: 'wf_dir', label: '低毛利' },
        { id: 'e4', source: 'wf_mgr', target: 'wf_end', label: '通过' },
        { id: 'e5', source: 'wf_dir', target: 'wf_end', label: '特批通过' }
      ]
    },
    screenView: { screenId: 'scr_none', title: '未启用', canvas: { width: 1920, height: 1080, theme: 'dark-tech' }, blocks: [] },
    mockData: structuredClone(baseMock)
  },
  {
    $schema: 'pde-spec-v1',
    meta: { projectId: 'proj_bom_quote_suite', pageId: 'page_quote_screen', pageName: '报价实时监控大屏', pageKind: 'screen', routePath: '/quote/screen', version: '1.0.0', prdSummary: '管理层报价总额、毛利率与状态分布大屏。' },
    domainModel: { entities: [structuredClone(baseEntity)] },
    layout: { gridCols: 12, rowHeight: 44, gap: 12 },
    blocks: [],
    workflow: { workflowId: 'wf_none', name: '未启用', nodes: [], edges: [] },
    screenView: {
      screenId: 'scr_quote_01', title: '报价与审批实时监控大屏', canvas: { width: 1920, height: 1080, theme: 'dark-tech' },
      blocks: [
        { id: 'scr_kpi_01', type: 'StatCards', title: '核心指标总览', grid: { x: 0, y: 0, w: 12, h: 2 }, props: { items: [{ label: '本月报价总额', value: '¥4,820,000' }, { label: '平均毛利率', value: '21.8%' }] } },
        { id: 'scr_chart_01', type: 'ChartPanel', title: '近14日报价趋势', grid: { x: 0, y: 2, w: 12, h: 6 }, props: { chartType: 'line', xAxis: 'date', yAxis: 'total_amount' } }
      ]
    },
    mockData: structuredClone(baseMock)
  }
];
