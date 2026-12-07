import type { BlockType, PdeBlock } from '../types/pde';
import { BUTTON_PRESETS } from './buttonPresets';

export interface BlockTemplateItem {
  type: BlockType;
  label: string;
  desc: string;
  defaultW: number;
  defaultH: number;
}

export const BLOCK_TEMPLATES: BlockTemplateItem[] = [
  { type: 'ButtonBar', label: '操作按钮栏 (ButtonBar)', desc: '按钮模板快速插入与交互配置', defaultW: 12, defaultH: 2 },
  { type: 'FormSection', label: '业务表单区块 (FormSection)', desc: '多列网格表单录入与提交按钮', defaultW: 12, defaultH: 7 },
  { type: 'FilterBar', label: '条件筛选栏 (FilterBar)', desc: '顶部检索条件与操作按钮区', defaultW: 12, defaultH: 2 },
  { type: 'DataTable', label: '业务数据表格 (DataTable)', desc: '带分页的明细列表', defaultW: 8, defaultH: 7 },
  { type: 'DetailCard', label: '详情与预警面板 (DetailCard)', desc: '字段展示与红线校验规则', defaultW: 4, defaultH: 7 },
  { type: 'StatCards', label: 'KPI 指标卡组 (StatCards)', desc: '核心汇总数据卡片栏', defaultW: 12, defaultH: 2 },
  { type: 'StepFlow', label: '状态进度条 (StepFlow)', desc: '流转阶段步骤展示', defaultW: 12, defaultH: 2 },
  { type: 'ChartPanel', label: '分析图表区块 (ChartPanel)', desc: '折线/柱状/饼图容器', defaultW: 6, defaultH: 6 },
  { type: 'EditableSubTable', label: '行内编辑子表 (EditableSubTable)', desc: '主子表一对多明细行内增删改', defaultW: 12, defaultH: 6 }
];

export function createBlockFromTemplate(type: BlockType, yOffset: number, entityId: string): PdeBlock {
  const tpl = BLOCK_TEMPLATES.find((t) => t.type === type)!;
  const id = `blk_${type.toLowerCase()}_${Date.now().toString().slice(-4)}`;
  const base: PdeBlock = { id, type, title: tpl.label.split(' ')[0], grid: { x: 0, y: yOffset, w: tpl.defaultW, h: tpl.defaultH }, bindEntity: entityId, props: {} };

  if (type === 'ButtonBar') {
    base.props = { align: 'left', buttons: [structuredClone(BUTTON_PRESETS[0].button), structuredClone(BUTTON_PRESETS[2].button)] };
  } else if (type === 'FormSection') {
    base.props = { columns: 2, formFields: ['quote_no', 'customer_name', 'total_amount', 'gross_margin'], submitText: '提交保存' };
  } else if (type === 'FilterBar') {
    base.props = { fields: ['quote_no', 'status'], actions: ['查询', '重置'] };
  } else if (type === 'DataTable') {
    base.props = { columns: ['quote_no', 'customer_name', 'total_amount', 'status'], pagination: true };
  } else if (type === 'DetailCard') {
    base.props = { displayFields: ['quote_no', 'gross_margin'], alertRule: 'gross_margin < 0.15' };
  } else if (type === 'StatCards') {
    base.props = { items: [{ label: '新增指标A', value: '128' }, { label: '新增指标B', value: '96.5%' }] };
  } else if (type === 'StepFlow') {
    base.props = { steps: ['提交申请', '主管审核', '总监特批', '归档生效'], currentStep: 1 };
  } else if (type === 'ChartPanel') {
    base.props = { chartType: 'bar', xAxis: 'customer_name', yAxis: 'total_amount' };
  } else if (type === 'EditableSubTable') {
    base.props = { subFieldKey: 'items', columns: [], allowAdd: true, allowDelete: true };
  }
  return base;
}
