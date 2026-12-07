import type { EntityField, PdeSchema } from '../types/pde';
import type { ProjectDictItem } from '../api/pdeDictClient';

export interface MockApiLog {
  id: string;
  time: string;
  method: string;
  url: string;
  status: number;
  durationMs: number;
  requestPayload: any;
  responseBody: any;
  summary: string;
}

const SAMPLE_COMPANIES = ['华东智能装备', '浙南精密制造', '杭城数字科技', '远航供应链集团', '星海重工机械', '云栖创新实验室'];
const SAMPLE_PERSONS = ['张明远', '李思琪', '王建国', '陈晓峰', '赵雅婷', '周文博'];
const SAMPLE_STATUSES = ['待主管审批', '审批通过', '待总监特批', '执行中', '已完成'];
const SAMPLE_CITIES = ['杭州', '上海', '苏州', '宁波', '深圳', '东莞'];

export function generateSingleMockRow(fields: EntityField[], index: number, projectDicts?: ProjectDictItem[]): Record<string, any> {
  const row: Record<string, any> = {
    id: `row_${Date.now().toString().slice(-4)}_${index + 1}`,
  };
  for (const f of fields) {
    const k = f.key.toLowerCase();
    const lbl = f.label || '';
    // 005b1: 字段绑定项目字典（dictCode）且字典存在非空 options 时，优先采样字典选项值
    if (f.dictCode && projectDicts?.length) {
      const dict = projectDicts.find((d) => d.dict_code === f.dictCode);
      if (dict?.options?.length) {
        const opts = dict.options;
        row[f.key] = opts[index % opts.length].value;
        continue;
      }
    }
    if (k.includes('no') || k.includes('code') || lbl.includes('编号') || lbl.includes('单号') || lbl.includes('编码')) {
      const prefix = k.includes('quote') ? 'QT' : k.includes('sup') ? 'SUP' : 'DOC';
      row[f.key] = `${prefix}-202611-${String(index + 1).padStart(3, '0')}`;
    } else if (k.includes('customer') || k.includes('supplier') || k.includes('company') || lbl.includes('客户') || lbl.includes('供应商') || lbl.includes('公司')) {
      row[f.key] = SAMPLE_COMPANIES[index % SAMPLE_COMPANIES.length];
    } else if (k.includes('contact') || k.includes('person') || k.includes('user') || k.includes('owner') || lbl.includes('联系人') || lbl.includes('负责人') || lbl.includes('代表')) {
      row[f.key] = SAMPLE_PERSONS[index % SAMPLE_PERSONS.length];
    } else if (k.includes('phone') || k.includes('mobile') || lbl.includes('手机') || lbl.includes('电话')) {
      row[f.key] = `138${String(10000000 + ((index + 1) * 135791) % 89999999)}`;
    } else if (k.includes('email') || lbl.includes('邮箱')) {
      row[f.key] = `contact${index + 1}@demo-corp.cn`;
    } else if (k.includes('city') || k.includes('address') || k.includes('location') || lbl.includes('城市') || lbl.includes('地址')) {
      row[f.key] = `${SAMPLE_CITIES[index % SAMPLE_CITIES.length]}市滨江区科技园 ${index + 1} 号`;
    } else if (k.includes('status') || k.includes('state') || lbl.includes('状态')) {
      row[f.key] = SAMPLE_STATUSES[index % SAMPLE_STATUSES.length];
    } else if (k.includes('margin') || k.includes('rate') || k.includes('ratio') || lbl.includes('率')) {
      row[f.key] = Number((0.14 + ((index * 0.045) % 0.25)).toFixed(3));
    } else if (k.includes('days') || k.includes('count') || k.includes('qty') || k.includes('quantity') || lbl.includes('天数') || lbl.includes('数量')) {
      row[f.key] = (index + 1) * 15;
    } else if (f.type === 'decimal' || f.type === 'number' || f.uiComponent === 'number' || k.includes('amount') || k.includes('price') || lbl.includes('金额') || lbl.includes('单价')) {
      row[f.key] = (index + 1) * 128000;
    } else if (f.type === 'date' || f.uiComponent === 'date' || k.includes('date') || k.includes('time') || lbl.includes('日期') || lbl.includes('时间')) {
      const day = String((index % 27) + 1).padStart(2, '0');
      row[f.key] = `2026-11-${day}`;
    } else if (f.uiComponent === 'switch' || k.startsWith('is_')) {
      row[f.key] = index % 2 === 0 ? '是' : '否';
    } else {
      row[f.key] = `${f.label || f.key}_示例${index + 1}`;
    }
  }
  return row;
}

export function generateMockDataset(page: PdeSchema, count = 5, projectDicts?: ProjectDictItem[]): Record<string, any>[] {
  const ent = page.domainModel.entities[0];
  const fields = ent?.fields || [];
  return Array.from({ length: count }, (_, i) => generateSingleMockRow(fields, i, projectDicts));
}

export function extractPageEndpoints(page: PdeSchema): Array<{ method: string; url: string; source: string; desc: string }> {
  const list: Array<{ method: string; url: string; source: string; desc: string }> = [];
  const seen = new Set<string>();
  const add = (method: string, url: string, source: string, desc: string) => {
    const cleanUrl = url.trim();
    if (!cleanUrl) return;
    const key = `${method.toUpperCase()} ${cleanUrl}`;
    if (seen.has(key)) return;
    seen.add(key);
    list.push({ method: method.toUpperCase(), url: cleanUrl, source, desc });
  };

  for (const f of page.domainModel.entities[0]?.fields || []) {
    if (f.apiSource?.endpoint) {
      add(f.apiSource.method || 'GET', f.apiSource.endpoint, `字段 [${f.label}]`, f.externalSourceDesc || '字段数据源接口');
    } else if (f.externalSourceDesc && f.externalSourceDesc.includes('/api/')) {
      const m = f.externalSourceDesc.match(/(GET|POST|PUT|DELETE)?\s*(\/api\/[^\s,，]+)/i);
      if (m) add(m[1] || 'GET', m[2], `字段 [${f.label}]`, f.externalSourceDesc);
    }
  }

  const walkBlocks = (blocks: any[]) => {
    for (const blk of blocks || []) {
      for (const btn of blk.props?.buttons || []) {
        const cfg = btn.actionConfig;
        if (cfg?.apiUrl) {
          add(cfg.apiMethod || 'POST', cfg.apiUrl, `按钮 [${btn.label}]`, btn.interaction || '按钮业务接口');
        } else if (btn.targetApi) {
          const m = btn.targetApi.match(/^(GET|POST|PUT|DELETE)\s+(.+)$/i);
          add(m ? m[1] : 'POST', m ? m[2] : btn.targetApi, `按钮 [${btn.label}]`, btn.interaction || '按钮接口');
        }
      }
      for (const act of blk.props?.rowActions || []) {
        const cfg = act.actionConfig;
        if (cfg?.apiUrl) {
          add(cfg.apiMethod || 'POST', cfg.apiUrl, `行操作 [${act.label}]`, act.interaction || '表格行操作接口');
        } else if (act.targetApi) {
          const m = act.targetApi.match(/^(GET|POST|PUT|DELETE)\s+(.+)$/i);
          add(m ? m[1] : 'POST', m ? m[2] : act.targetApi, `行操作 [${act.label}]`, act.interaction || '表格行操作接口');
        }
      }
      if (blk.type === 'TabGroup' && Array.isArray(blk.props?.tabs)) {
        for (const tb of blk.props.tabs) walkBlocks(tb.blocks || []);
      }
    }
  };
  walkBlocks(page.blocks || []);

  if (!list.length) {
    const base = page.meta.routePath || '/api/items';
    add('GET', `/api${base}`, '默认列表接口', '查询列表数据');
    add('POST', `/api${base}`, '默认保存接口', '新增/保存记录');
  }
  return list;
}

export async function simulateMockApiCall(opts: {
  method: string;
  url: string;
  payload: any;
  rowsStore: Record<string, any>[];
  fields: EntityField[];
}): Promise<{ log: MockApiLog; updatedRows?: Record<string, any>[]; message: string }> {
  const start = performance.now();
  await new Promise((r) => setTimeout(r, 120));

  let method = (opts.method || 'POST').toUpperCase();
  let url = (opts.url || '/api/mock').trim();
  const inlineMatch = url.match(/^(GET|POST|PUT|DELETE)\s+(.+)$/i);
  if (inlineMatch) {
    method = inlineMatch[1].toUpperCase();
    url = inlineMatch[2].trim();
  }

  let updatedRows: Record<string, any>[] | undefined;
  let responseData: any = { ok: true };
  let summary = '';

  if (method === 'GET') {
    const filters = opts.payload && typeof opts.payload === 'object' ? opts.payload : {};
    const activeEntries = Object.entries(filters).filter(([, v]) => v !== undefined && v !== null && String(v).trim() !== '');
    const filtered = activeEntries.length
      ? opts.rowsStore.filter((row) =>
          activeEntries.every(([k, v]) => String(row[k] ?? '').toLowerCase().includes(String(v).toLowerCase()))
        )
      : [...opts.rowsStore];
    responseData = { code: 200, total: filtered.length, list: filtered };
    summary = `查询返回 ${filtered.length} 条 Mock 记录`;
  } else if (method === 'DELETE' || url.includes('delete') || url.includes('remove')) {
    const targetIds = new Set<any>();
    if (Array.isArray(opts.payload?.ids)) opts.payload.ids.forEach((id: any) => targetIds.add(id));
    if (opts.payload?.id !== undefined) targetIds.add(opts.payload.id);
    if (targetIds.size > 0) {
      updatedRows = opts.rowsStore.filter((r, idx) => !targetIds.has(r.id ?? idx));
    } else if (opts.rowsStore.length > 0) {
      updatedRows = opts.rowsStore.slice(1);
    }
    const delCount = opts.rowsStore.length - (updatedRows?.length ?? opts.rowsStore.length);
    responseData = { code: 200, deleted: delCount };
    summary = `模拟删除成功（移除 ${delCount} 条记录）`;
  } else if (method === 'PUT' || method === 'PATCH' || url.includes('approve') || url.includes('audit') || url.includes('update')) {
    const targetId = opts.payload?.id;
    const matchIdx = targetId !== undefined ? opts.rowsStore.findIndex((r) => r.id === targetId) : 0;
    const idx = matchIdx >= 0 ? matchIdx : 0;
    const newRow = { ...(opts.rowsStore[idx] || {}), ...(opts.payload || {}) };
    if (url.includes('approve') || url.includes('audit')) {
      newRow.status = '审批通过';
    }
    if (opts.rowsStore.length) {
      updatedRows = opts.rowsStore.map((r, i) => (i === idx ? newRow : r));
    } else {
      updatedRows = [newRow];
    }
    responseData = { code: 200, data: newRow };
    summary = url.includes('approve') ? '模拟审批通过，状态已更新' : `模拟修改更新成功 (id=${newRow.id ?? '首行'})`;
  } else {
    // POST create/submit：严格只保留当前表单实际提交的字段（与正式生成代码一致，不掺杂实体表其他无关字段）
    const cleanPayload = opts.payload && typeof opts.payload === 'object' ? { ...opts.payload } : {};
    const created = {
      id: `row_${Date.now().toString().slice(-4)}_${opts.rowsStore.length + 1}`,
      ...cleanPayload,
    };
    updatedRows = [created, ...opts.rowsStore];
    responseData = { code: 200, data: created };
    summary = `模拟提交保存成功（提交 ${Object.keys(cleanPayload).length} 个表单字段）`;
  }

  const durationMs = Math.max(12, Math.round(performance.now() - start));
  const log: MockApiLog = {
    id: `api_${Date.now().toString().slice(-5)}_${Math.floor(Math.random() * 90 + 10)}`,
    time: new Date().toLocaleTimeString(),
    method,
    url,
    status: 200,
    durationMs,
    requestPayload: opts.payload ?? {},
    responseBody: responseData,
    summary,
  };

  return { log, updatedRows, message: `${method} ${url} → ${summary}` };
}


export async function simulateFieldInitApi(field: EntityField): Promise<{ value: any; log: MockApiLog }> {
  const start = performance.now();
  await new Promise((r) => setTimeout(r, 80));
  const method = field.apiSource?.method || 'GET';
  const url = field.apiSource?.endpoint || '/api/init/field';
  const valPath = field.apiSource?.valuePath || 'data.value';
  const k = field.key.toLowerCase();

  let mockVal: any = `${field.label}_初始值`;
  if (k.includes('status') || k.includes('state') || field.label.includes('状态')) {
    mockVal = '草稿 / 待提交';
  } else if (k.includes('org') || k.includes('dept') || field.label.includes('组织') || field.label.includes('部门')) {
    mockVal = '华东智能制造事业部';
  } else if (k.includes('user') || k.includes('creator') || k.includes('publisher') || field.label.includes('人')) {
    mockVal = '张明远 (工号 1024)';
  } else if (k.includes('no') || k.includes('code') || field.label.includes('编号') || field.label.includes('单号')) {
    mockVal = `AUTO-${new Date().toISOString().slice(0, 10).replace(/-/g, '')}-088`;
  }

  const responseBody: Record<string, any> = { code: 200, data: { value: mockVal } };
  if (valPath.startsWith('data.')) {
    const subKey = valPath.slice(5);
    if (subKey) responseBody.data[subKey] = mockVal;
  }

  const log: MockApiLog = {
    id: `init_${Date.now().toString().slice(-5)}_${Math.floor(Math.random() * 90 + 10)}`,
    time: new Date().toLocaleTimeString(),
    method,
    url,
    status: 200,
    durationMs: Math.max(10, Math.round(performance.now() - start)),
    requestPayload: { fieldKey: field.key, trigger: field.apiSource?.trigger || 'on_load' },
    responseBody,
    summary: `初始化回填 [${field.label}] = ${mockVal}`,
  };
  return { value: mockVal, log };
}
