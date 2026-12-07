import type {
  EntityField,
  FieldEventRule,
  FieldEventAction,
  ButtonActionConfig,
  PageOpenMode,
} from '../types/pde';
import { evaluateAggregateExpression } from './subtableCompute';

export interface PageRuntimeContext {
  formState: Record<string, any>;
  fieldStates: Record<string, { visible: boolean; disabled: boolean; required: boolean }>;
  selectedRows?: any[];
  currentRow?: Record<string, any>;
  onReloadTable?: () => void;
  onReloadOptions?: (targetField: string, paramValue: any) => void;
  onOpenModal?: (pageKey: string, params: Record<string, any>, row?: Record<string, any>) => void;
  onNavigate?: (pageKey: string, params: Record<string, any>, row?: Record<string, any>) => void;
  onCloseModal?: () => void;
  onApiRequest?: (config: ButtonActionConfig, payload: any) => Promise<void>;
  onInvokeHook?: (hookName: string, ctx: PageRuntimeContext) => void;
  onNotify?: (type: 'success' | 'warning' | 'info' | 'error', message: string) => void;
  onConfirm?: (message: string) => Promise<boolean>;
}

function evaluateSafeExpr(expr: string, val: any, form: Record<string, any>): any {
  if (!expr || !expr.trim()) return true;
  try {
    const keys = Object.keys(form);
    const values = Object.values(form);
    const fn = new Function('val', 'form', ...keys, `return (${expr});`);
    return fn(val, form, ...values);
  } catch (err) {
    console.warn(`[PDE ActionRunner] 表达式求值失败: "${expr}"`, err);
    return undefined;
  }
}

function resolveParamMapping(
  mapping: Record<string, string> | undefined,
  ctx: PageRuntimeContext
): Record<string, any> {
  if (!mapping) return {};
  const result: Record<string, any> = {};
  for (const [k, rawTpl] of Object.entries(mapping)) {
    const match = rawTpl.match(/^\{\{(.+?)\}\}$/);
    if (match) {
      const path = match[1].trim();
      if (path.startsWith('row.')) {
        result[k] = ctx.currentRow?.[path.slice(4)];
      } else if (path.startsWith('form.')) {
        result[k] = ctx.formState?.[path.slice(5)];
      } else {
        result[k] = ctx.formState?.[path];
      }
    } else {
      result[k] = rawTpl;
    }
  }
  return result;
}

export function runFieldEvents(
  rules: FieldEventRule[] | undefined,
  trigger: 'onChange' | 'onBlur' | 'onEnter',
  currentValue: any,
  ctx: PageRuntimeContext
) {
  if (!rules || rules.length === 0) return;

  for (const rule of rules) {
    if (rule.trigger !== trigger) continue;
    if (rule.condition) {
      const passed = Boolean(evaluateSafeExpr(rule.condition, currentValue, ctx.formState));
      if (!passed) continue;
    }
    for (const action of rule.actions) {
      executeFieldAction(action, currentValue, ctx);
    }
  }
}

function executeFieldAction(
  action: FieldEventAction,
  currentValue: any,
  ctx: PageRuntimeContext
) {
  switch (action.type) {
    case 'setFieldValue':
      ctx.formState[action.target] = action.value;
      break;
    case 'compute': {
      const computed = evaluateSafeExpr(action.expr, currentValue, ctx.formState);
      if (computed !== undefined && !Number.isNaN(computed)) {
        ctx.formState[action.target] =
          typeof computed === 'number' ? Math.round(computed * 100) / 100 : computed;
      }
      break;
    }
    case 'setFieldState': {
      if (!ctx.fieldStates[action.target]) {
        ctx.fieldStates[action.target] = { visible: true, disabled: false, required: false };
      }
      const state = ctx.fieldStates[action.target];
      if (action.visible !== undefined) state.visible = action.visible;
      if (action.disabled !== undefined) state.disabled = action.disabled;
      if (action.required !== undefined) state.required = action.required;
      break;
    }
    case 'reloadOptions':
      ctx.onReloadOptions?.(action.target, currentValue);
      break;
    case 'triggerSearch':
      ctx.onReloadTable?.();
      break;
  }
}

export async function runButtonAction(
  config: ButtonActionConfig | undefined,
  ctx: PageRuntimeContext
) {
  if (!config) return;

  switch (config.actionType) {
    case 'hook': {
      if (!config.onClickHook) {
        ctx.onNotify?.('warning', '该按钮尚未配置 onClickHook 钩子名称');
        return;
      }
      if (ctx.onInvokeHook) {
        ctx.onInvokeHook(config.onClickHook, ctx);
      } else {
        ctx.onNotify?.(
          'info',
          `[Hook 触发] 将调用 *.logic.ts 中的 ${config.onClickHook}(ctx)`
        );
      }
      break;
    }
    case 'openModal': {
      if (!config.targetPageKey) return;
      const params = {
        ...(config.pageMode ? { mode: config.pageMode } : {}),
        ...resolveParamMapping(config.paramMapping, ctx),
      };
      ctx.onOpenModal?.(config.targetPageKey, params, ctx.currentRow);
      break;
    }
    case 'navigate': {
      if (!config.targetPageKey) return;
      const params = {
        ...(config.pageMode ? { mode: config.pageMode } : {}),
        ...resolveParamMapping(config.paramMapping, ctx),
      };
      ctx.onNavigate?.(config.targetPageKey, params, ctx.currentRow);
      break;
    }
    case 'uiAction': {
      if (config.uiCommand === 'resetForm') {
        Object.keys(ctx.formState).forEach((k) => {
          ctx.formState[k] = undefined;
        });
        ctx.onReloadTable?.();
      } else if (config.uiCommand === 'copyField' && config.uiCommandTarget) {
        const text = String(ctx.currentRow?.[config.uiCommandTarget] ?? '');
        navigator.clipboard?.writeText(text);
        ctx.onNotify?.('success', `已复制: ${text}`);
      }
      break;
    }
    case 'apiRequest': {
      if (config.confirmText && ctx.onConfirm) {
        const ok = await ctx.onConfirm(config.confirmText);
        if (!ok) return;
      }
      let payload: any = {};
      if (config.payloadMode === 'form') {
        payload = { ...ctx.formState };
      } else if (config.payloadMode === 'rowId') {
        payload = { id: ctx.currentRow?.id };
      } else if (config.payloadMode === 'selectedIds') {
        payload = { ids: (ctx.selectedRows || []).map((r) => r.id) };
      }
      if (ctx.onApiRequest) {
        await ctx.onApiRequest(config, payload);
      } else {
        ctx.onNotify?.(
          'success',
          `[模拟请求] ${config.apiMethod || 'POST'} ${config.apiUrl || '/api/...'} 参数: ${JSON.stringify(payload)}`
        );
      }
      if (config.onSuccessAction === 'reloadTable') ctx.onReloadTable?.();
      if (config.onSuccessAction === 'closeModal') ctx.onCloseModal?.();
      if (config.onSuccessAction === 'reloadAndClose') {
        ctx.onReloadTable?.();
        ctx.onCloseModal?.();
      }
      break;
    }
  }
}


/**
 * 3. 自动执行所有计算字段契约 (sourceType === 'computed' && computeSpec.expression)
 * 即使未手动填写 dependsOn，也会自动解析表达式中的字段引用并实时重算
 */
export function runComputedFields(
  fields: EntityField[] | undefined,
  ctx: PageRuntimeContext,
  changedFieldKey?: string
) {
  if (!fields || !fields.length) return;
  for (const f of fields) {
    if (f.sourceType !== 'computed' || !f.computeSpec?.expression) continue;
    const expr = f.computeSpec.expression.trim();
    if (!expr) continue;

    if (changedFieldKey) {
      const explicitDeps = Array.isArray(f.computeSpec.dependsOn) ? f.computeSpec.dependsOn.filter(Boolean) : [];
      const referencedInExpr = new RegExp(`\\b${changedFieldKey}\\b`).test(expr);
      if (explicitDeps.length > 0 && !explicitDeps.includes(changedFieldKey) && !referencedInExpr) {
        continue;
      }
      if (explicitDeps.length === 0 && !referencedInExpr) {
        continue;
      }
    }

    // 006a2: 聚合公式（SUM/COUNT/AVG）优先走专用求值器，随子表变更实时刷新主表聚合字段
    if (/\b(SUM|COUNT|AVG)\s*\(/.test(expr)) {
      const aggVal = evaluateAggregateExpression(expr, ctx.formState, f.computeSpec.precision ?? 2);
      if (aggVal !== undefined) {
        ctx.formState[f.key] = aggVal;
        continue;
      }
    }

    const rawVal = evaluateSafeExpr(expr, ctx.formState[f.key], ctx.formState);
    if (rawVal !== undefined && rawVal !== null && !Number.isNaN(rawVal)) {
      if (typeof rawVal === 'number' && Number.isFinite(rawVal)) {
        const precision = typeof f.computeSpec.precision === 'number' ? f.computeSpec.precision : 2;
        const factor = Math.pow(10, precision);
        ctx.formState[f.key] = Math.round(rawVal * factor) / factor;
      } else {
        ctx.formState[f.key] = rawVal;
      }
    }
  }
}


export function isFieldReadonly(
  field: EntityField | undefined,
  pageMode: PageOpenMode = 'create',
  runtimeDisabled?: boolean
): boolean {
  if (runtimeDisabled) return true;
  if (pageMode === 'view') return true;
  if (!field) return false;
  if (field.sourceType === 'computed' && field.computeSpec?.readonly !== false) return true;
  if (field.sourceType === 'external_api' && field.apiSource?.readonly !== false) return true;
  if (pageMode === 'edit' && field.editableOnCreateOnly) return true;
  return false;
}

export async function runOnLoadApiFields(
  fields: EntityField[] | undefined,
  ctx: PageRuntimeContext,
  pageMode: PageOpenMode = 'create',
  fetchMockValue?: (field: EntityField) => Promise<any>
) {
  if (!fields || !fields.length) return;
  let updated = false;
  for (const f of fields) {
    if (f.sourceType !== 'external_api' || !f.apiSource?.endpoint) continue;
    const trigger = f.apiSource.trigger || 'on_load';
    if (trigger !== 'on_load') continue;
    const hasExisting = ctx.formState[f.key] !== undefined && ctx.formState[f.key] !== null && ctx.formState[f.key] !== '';
    if (pageMode !== 'create' && hasExisting) continue;

    if (fetchMockValue) {
      const val = await fetchMockValue(f);
      if (val !== undefined) {
        ctx.formState[f.key] = val;
        updated = true;
      }
    }
  }
  if (updated) {
    runComputedFields(fields, ctx);
  }
}
