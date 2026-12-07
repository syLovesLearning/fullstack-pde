import type { ProjectDictItem } from '../api/pdeDictClient';
import type { ActionButtonItem, PageOpenMode, PdeSchema } from '../types/pde';
import { runButtonAction, type PageRuntimeContext } from './actionRunner';
import { exportRowsAsCsvDownload } from './excelFrontendSnippet';
import { simulateMockApiCall, type MockApiLog } from './mockApiEngine';
import { buildSubTablePayload, pickBlockPayload } from './demoPreviewRuntime';

export interface DemoActionDeps {
  activePage: { value: PdeSchema };
  activePageMode: { value: PageOpenMode };
  allPages: PdeSchema[];
  projectDicts?: ProjectDictItem[];
  mockRows: { value: Record<string, any>[] };
  displayedRows: { value: Record<string, any>[] };
  selectedRowIds: { value: any[] };
  filterState: Record<string, any>;
  formState: Record<string, any>;
  apiLogs: MockApiLog[];
  flashToast: (msg: string) => void;
  buildCtx: (row?: Record<string, any>) => PageRuntimeContext;
}

export function triggerDemoButton(btn: ActionButtonItem, deps: DemoActionDeps, row?: Record<string, any>): void {
  const cfgApi = `${btn.actionConfig?.apiUrl || ''}${btn.targetApi || ''}`;
  const pg = deps.activePage.value;
  if (btn.label.includes('导出 Excel') || btn.actionConfig?.uiCommand === 'exportStream' || cfgApi.includes('/excel/export')) {
    const fields = pg.domainModel.entities[0]?.fields || [];
    const dtBlk = pg.blocks.find((b) => b.type === 'DataTable');
    const cols: string[] = dtBlk?.props?.columns || fields.map((f) => f.key);
    exportRowsAsCsvDownload(`${pg.meta.pageId}-mock.csv`, cols, fields, deps.displayedRows.value, deps.projectDicts);
    deps.apiLogs.unshift({
      id: `log_xls_export_${Date.now()}`, time: new Date().toLocaleTimeString(), method: 'GET',
      url: `/api/${pg.meta.pageId}/excel/export`, status: 200, durationMs: 12,
      requestPayload: { filteredRows: deps.displayedRows.value.length },
      responseBody: { format: 'csv', rows: deps.displayedRows.value.length },
      summary: `演示态导出：已下载 ${deps.displayedRows.value.length} 条筛选后 Mock 数据的 CSV 文件`,
    });
    deps.flashToast('📤 已导出当前筛选数据 CSV（演示态一键下载）');
    return;
  }
  if (btn.label.includes('导入 Excel') || cfgApi.includes('/excel/import')) {
    const errField = pg.domainModel.entities[0]?.fields?.[0]?.key || 'name';
    const simRes = { inserted: 2, updated: 1, errors: [{ row: 4, field: errField, message: '示例校验错误' }] };
    deps.apiLogs.unshift({
      id: `log_xls_import_${Date.now()}`, time: new Date().toLocaleTimeString(), method: 'POST',
      url: `/api/${pg.meta.pageId}/excel/import`, status: 200, durationMs: 18,
      requestPayload: { file: 'demo-import.xlsx' }, responseBody: simRes,
      summary: `模拟导入校验：新增 ${simRes.inserted} 条 / 更新 ${simRes.updated} 条 / 错误 ${simRes.errors.length} 条`,
    });
    deps.flashToast('📥 模拟导入完成：新增 2、更新 1、错误 1（第 4 行字段校验失败，详见接口日志）');
    return;
  }
  const defaultChild = deps.allPages.find((p) => p.meta.parentPageId === pg.meta.pageId);
  const inferredMode: PageOpenMode = btn.label.includes('详情') || btn.label.includes('查看') ? 'view' : row ? 'edit' : 'create';
  const cfg = btn.actionConfig || {
    actionType: btn.targetApi ? 'apiRequest' : (row && defaultChild) ? 'openModal' : 'hook',
    targetPageKey: defaultChild?.meta.pageId,
    pageMode: inferredMode,
    paramMapping: row ? { mode: inferredMode, id: '{{row.id}}' } : { mode: 'create' },
    apiUrl: btn.targetApi,
    payloadMode: row ? 'rowId' : deps.selectedRowIds.value.length ? 'selectedIds' : 'form',
    confirmText: btn.confirmRequired ? `确认执行「${btn.label}」？` : undefined,
    onClickHook: `on${btn.id.replace(/[^a-zA-Z0-9]/g, '')}`,
  };
  void runButtonAction(cfg, deps.buildCtx(row));
}

export async function submitDemoForm(
  blk: any,
  pg: PdeSchema,
  mode: PageOpenMode,
  sourceState: Record<string, any>,
  rowId: any,
  deps: DemoActionDeps,
): Promise<boolean> {
  const isEdit = mode === 'edit';
  const payload = {
    ...(isEdit && rowId !== undefined ? { id: rowId } : {}),
    ...pickBlockPayload(blk, sourceState),
    ...buildSubTablePayload(pg, sourceState),
  };
  const res = await simulateMockApiCall({
    method: isEdit ? 'PUT' : 'POST',
    url: isEdit ? `/api${pg.meta.routePath}/${payload.id || 'update'}` : `/api${pg.meta.routePath}`,
    payload,
    rowsStore: deps.mockRows.value,
    fields: deps.activePage.value.domainModel.entities[0]?.fields || [],
  });
  deps.apiLogs.unshift(res.log);
  if (res.updatedRows) deps.mockRows.value = res.updatedRows;
  return true;
}
