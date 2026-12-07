// 006c2: Excel 前端导入/导出代码片段生成器 —— 列表页一键导出与批量上传导入的开箱即用模板。
import type { ActionButtonItem, EntityField, PdeBlock, PdeSchema } from '../types/pde';
import type { ProjectDictItem } from '../api/pdeDictClient';

const EXPORT_LABEL = '导出 Excel';
const IMPORT_LABEL = '导入 Excel';

/** 收集页面全部按钮（含 TabGroup 嵌套区块与表格行操作）。 */
function collectPageButtons(page: PdeSchema): ActionButtonItem[] {
  const found: ActionButtonItem[] = [];
  const scan = (blocks: PdeBlock[] = []) => {
    for (const blk of blocks || []) {
      found.push(...((blk.props?.buttons || []) as ActionButtonItem[]));
      found.push(...((blk.props?.rowActions || []) as ActionButtonItem[]));
      if (blk.type === 'TabGroup') {
        for (const tab of blk.props?.tabs || []) scan(tab?.blocks || []);
      }
    }
  };
  scan(page.blocks || []);
  return found;
}

/** 判断页面是否挂载「导出 Excel / 导入 Excel」按钮（按钮文案 + actionConfig 双通道识别）。 */
export function hasExcelButtons(page: PdeSchema): { hasExport: boolean; hasImport: boolean } {
  let hasExport = false;
  let hasImport = false;
  for (const btn of collectPageButtons(page)) {
    const cfg = btn.actionConfig;
    const apiText = `${cfg?.apiUrl || ''} ${btn.targetApi || ''}`;
    if (btn.label.includes(EXPORT_LABEL) || cfg?.uiCommand === 'exportStream' || apiText.includes('/excel/export')) {
      hasExport = true;
    }
    if (btn.label.includes(IMPORT_LABEL) || apiText.includes('/excel/import')) {
      hasImport = true;
    }
  }
  return { hasExport, hasImport };
}

/** 生成 Element Plus 导入弹窗模板片段：模板下载链接 + el-upload 上传 + 汇总统计 + 错误行回显表格。 */
export function renderExcelImportModalVue(slug: string): string {
  return `
    <!-- 006c2: Excel 批量导入弹窗（模板下载 / 文件上传 / 汇总统计 / 错误行回显） -->
    <el-dialog v-model="excelImport.visible" title="批量导入 Excel" width="640px">
      <div class="excel-import-bar">
        <a class="excel-tpl-link" href="/api/${slug}/excel/template" download>⬇ 下载导入模板</a>
        <el-upload
          class="excel-upload"
          action="/api/${slug}/excel/import"
          accept=".xlsx,.xls"
          :show-file-list="false"
          :on-success="onExcelUploadSuccess"
          :on-error="onExcelUploadError"
        >
          <el-button type="primary">选择文件并导入</el-button>
        </el-upload>
      </div>
      <el-alert
        v-if="excelImport.summary"
        :title="excelImport.summary"
        :type="excelImport.errors.length ? 'warning' : 'success'"
        :closable="false"
      />
      <el-table v-if="excelImport.errors.length" :data="excelImport.errors" size="small" max-height="260">
        <el-table-column prop="row" label="行号" width="80" />
        <el-table-column prop="field" label="字段" width="160" />
        <el-table-column prop="message" label="错误原因" />
      </el-table>
      <template #footer>
        <el-button @click="excelImport.visible = false">关闭</el-button>
      </template>
    </el-dialog>`;
}

/** 生成导出下载 / 打开导入弹窗 / 上传成功自动刷新表格的脚本片段（嵌入 generated.vue setup）。 */
export function renderExcelScriptSnippet(slug: string): string {
  return `
// 006c2: Excel 导入/导出运行时 —— 触发流式导出、打开导入弹窗、上传成功后自动刷新表格
const excelImport = reactive({ visible: false, summary: '', errors: [] as Array<{ row: number; field: string; message: string }> });

const exportExcelStream = () => {
  window.open('/api/${slug}/excel/export', '_blank');
};

const openExcelImportModal = () => {
  excelImport.summary = '';
  excelImport.errors = [];
  excelImport.visible = true;
};

const onExcelUploadSuccess = (res: any) => {
  const errs = Array.isArray(res?.errors) ? res.errors : [];
  excelImport.errors = errs;
  excelImport.summary = '导入完成：新增 ' + (res?.inserted ?? 0) + ' 条 / 更新 ' + (res?.updated ?? 0) + ' 条 / 错误 ' + errs.length + ' 条';
  if (!errs.length) excelImport.visible = false;
  ctx.reloadTable();
};

const onExcelUploadError = () => {
  excelImport.summary = '导入失败：文件解析或网络异常，请检查导入模板格式';
};`;
}

/** 演示态一键下载带 BOM 的 UTF-8 CSV 样例（字典字段自动转译中文 label）。 */
export function exportRowsAsCsvDownload(
  filename: string,
  columns: string[],
  fields: EntityField[],
  rows: Record<string, any>[],
  projectDicts?: ProjectDictItem[]
): void {
  const fieldOf = (col: string) => fields.find((f) => f.key === col);
  const cellText = (row: Record<string, any>, col: string): string => {
    const field = fieldOf(col);
    const raw = row[col];
    if (field?.dictCode && projectDicts?.length) {
      const dict = projectDicts.find((d) => d.dict_code === field.dictCode);
      const hit = dict?.options?.find((o) => String(o.value) === String(raw ?? ''));
      if (hit) return hit.label;
    }
    return raw === undefined || raw === null ? '' : String(raw);
  };
  const esc = (v: string) => (/[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v);
  const lines = [
    columns.map((c) => esc(fieldOf(c)?.label || c)).join(','),
    ...rows.map((r) => columns.map((c) => esc(cellText(r, c))).join(',')),
  ];
  const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
