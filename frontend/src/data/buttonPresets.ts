import type { ActionButtonItem } from '../types/pde';

export interface ButtonPresetTpl {
  name: string;
  button: ActionButtonItem;
}

export const BUTTON_PRESETS: ButtonPresetTpl[] = [
  { name: '查询检索按钮', button: { id: 'btn_query', label: '查询', variant: 'primary', interaction: '按条件刷新列表', targetApi: 'GET /api/list', confirmRequired: false } },
  { name: '重置条件按钮', button: { id: 'btn_reset', label: '重置', variant: 'default', interaction: '清空筛选条件', confirmRequired: false } },
  { name: '新增单据按钮', button: { id: 'btn_create', label: '新建单据', variant: 'primary', interaction: '打开新建表单页', targetApi: 'POST /api/create', confirmRequired: false } },
  { name: '审批通过按钮', button: { id: 'btn_approve', label: '审批通过', variant: 'primary', interaction: '推进审批流为通过', targetApi: 'POST /api/approve', confirmRequired: true } },
  { name: '驳回退回按钮', button: { id: 'btn_reject', label: '驳回', variant: 'danger', interaction: '记录驳回原因并退回', targetApi: 'POST /api/reject', confirmRequired: true } },
  { name: '导出报表按钮', button: { id: 'btn_export', label: '导出数据', variant: 'ghost', interaction: '导出当前列表数据', targetApi: 'GET /api/export', confirmRequired: false } },
  { name: '导出 Excel 按钮', button: { id: 'btn_export_excel', label: '导出 Excel', variant: 'default', interaction: '触发后端流式导出当前列表为 Excel 文件', targetApi: 'GET /api/<slug>/excel/export', confirmRequired: false, actionConfig: { actionType: 'uiAction', uiCommand: 'exportStream' } } },
  { name: '导入 Excel 按钮', button: { id: 'btn_import_excel', label: '导入 Excel', variant: 'default', interaction: '弹窗上传 Excel 批量导入并回显错误行', targetApi: 'POST /api/<slug>/excel/import', confirmRequired: false, actionConfig: { actionType: 'apiRequest', apiMethod: 'POST', apiUrl: '/api/excel/import', payloadMode: 'form' } } }
];
