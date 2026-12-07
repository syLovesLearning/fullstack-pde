import type { UiComponentProps, UiComponentType } from '../types/pde';

export interface ElementComponentMeta {
  value: UiComponentType;
  label: string;
  shortLabel: string;
  elTag: string;
  defaultDataType: 'string' | 'decimal' | 'enum' | 'date' | 'boolean' | 'array';
  hasNumericRange?: boolean;
  hasDateRange?: boolean;
  hasOptions?: boolean;
  defaultProps?: UiComponentProps;
}

export const ELEMENT_COMPONENT_CATALOG: ElementComponentMeta[] = [
  { value: 'input', label: '单行输入 (el-input)', shortLabel: '单行', elTag: 'el-input', defaultDataType: 'string' },
  { value: 'textarea', label: '多行文本 (el-input textarea)', shortLabel: '多行', elTag: 'el-input', defaultDataType: 'string' },
  { value: 'number', label: '数字输入 (el-input-number)', shortLabel: '数字', elTag: 'el-input-number', defaultDataType: 'decimal', hasNumericRange: true, defaultProps: { min: 0, max: 99999999, step: 1, precision: 2, controlsPosition: 'right' } },
  { value: 'select', label: '单选下拉 (el-select)', shortLabel: '下拉', elTag: 'el-select', defaultDataType: 'enum', hasOptions: true, defaultProps: { filterable: true, clearable: true, options: [{ label: '选项一', value: '1' }, { label: '选项二', value: '2' }] } },
  { value: 'multi_select', label: '多选下拉 (el-select multiple)', shortLabel: '多选下拉', elTag: 'el-select', defaultDataType: 'array', hasOptions: true, defaultProps: { multiple: true, filterable: true, clearable: true, options: [{ label: '选项一', value: '1' }, { label: '选项二', value: '2' }] } },
  { value: 'cascader', label: '级联选择 (el-cascader)', shortLabel: '级联', elTag: 'el-cascader', defaultDataType: 'array', hasOptions: true, defaultProps: { clearable: true, filterable: true } },
  { value: 'tree_select', label: '树形选择 (el-tree-select)', shortLabel: '树选择', elTag: 'el-tree-select', defaultDataType: 'string', hasOptions: true, defaultProps: { clearable: true, filterable: true } },
  { value: 'relation_picker', label: '关联主数据弹窗 (relation_picker)', shortLabel: '主数据弹窗', elTag: 'PdeRelationPicker', defaultDataType: 'string' },
  { value: 'radio', label: '单选框组 (el-radio-group)', shortLabel: '单选组', elTag: 'el-radio-group', defaultDataType: 'enum', hasOptions: true, defaultProps: { options: [{ label: '是', value: '1' }, { label: '否', value: '0' }] } },
  { value: 'checkbox', label: '多选框组 (el-checkbox-group)', shortLabel: '多选组', elTag: 'el-checkbox-group', defaultDataType: 'array', hasOptions: true, defaultProps: { options: [{ label: '选项A', value: 'A' }, { label: '选项B', value: 'B' }] } },
  { value: 'switch', label: '开关切换 (el-switch)', shortLabel: '开关', elTag: 'el-switch', defaultDataType: 'boolean', defaultProps: { activeText: '是', inactiveText: '否' } },
  { value: 'slider', label: '滑块输入 (el-slider)', shortLabel: '滑块', elTag: 'el-slider', defaultDataType: 'decimal', hasNumericRange: true, defaultProps: { min: 0, max: 100, step: 1 } },
  { value: 'rate', label: '评分组件 (el-rate)', shortLabel: '评分', elTag: 'el-rate', defaultDataType: 'decimal', hasNumericRange: true, defaultProps: { max: 5 } },
  { value: 'color', label: '颜色选择 (el-color-picker)', shortLabel: '颜色', elTag: 'el-color-picker', defaultDataType: 'string' },
  { value: 'date', label: '日期选择 (el-date-picker date)', shortLabel: '日期', elTag: 'el-date-picker', defaultDataType: 'date', defaultProps: { valueFormat: 'YYYY-MM-DD' } },
  { value: 'daterange', label: '日期范围 (el-date-picker daterange)', shortLabel: '日期范围', elTag: 'el-date-picker', defaultDataType: 'array', hasDateRange: true, defaultProps: { rangeSeparator: '至', startPlaceholder: '开始日期', endPlaceholder: '结束日期', valueFormat: 'YYYY-MM-DD' } },
  { value: 'datetime', label: '日期时间 (el-date-picker datetime)', shortLabel: '日期时间', elTag: 'el-date-picker', defaultDataType: 'date', defaultProps: { valueFormat: 'YYYY-MM-DD HH:mm:ss' } },
  { value: 'datetimerange', label: '时间范围 (el-date-picker datetimerange)', shortLabel: '时间范围', elTag: 'el-date-picker', defaultDataType: 'array', hasDateRange: true, defaultProps: { rangeSeparator: '至', startPlaceholder: '开始时间', endPlaceholder: '结束时间', valueFormat: 'YYYY-MM-DD HH:mm:ss' } },
  { value: 'time', label: '纯时间选择 (el-time-picker)', shortLabel: '时间', elTag: 'el-time-picker', defaultDataType: 'string', defaultProps: { valueFormat: 'HH:mm:ss' } },
  { value: 'upload', label: '附件上传 (el-upload)', shortLabel: '上传', elTag: 'el-upload', defaultDataType: 'array', defaultProps: { limit: 5, accept: '*' } },
  { value: 'custom', label: '自定义业务插槽 (slot)', shortLabel: '自定义', elTag: 'slot', defaultDataType: 'string' },
];

export function getComponentMeta(comp?: UiComponentType): ElementComponentMeta | undefined {
  return ELEMENT_COMPONENT_CATALOG.find((c) => c.value === comp);
}
