import type { ProjectDictItem } from '../api/pdeDictClient';
import type { ActionButtonItem, EntityField, FieldOptionItem, PdeBlock, PdeSchema } from '../types/pde';
import { runComputedFields } from './actionRunner';
import { recomputeSubtableRows } from './subtableCompute';

export const RBAC_ROLES = ['admin', 'user', 'readonly'];
export const RBAC_GROUPS = ['public', 'engineering', 'product', 'finance'];

export function collectFormKeys(pg: PdeSchema): string[] {
  const keys = new Set<string>();
  for (const blk of pg.blocks || []) {
    if (blk.type === 'FormSection' && Array.isArray(blk.props?.formFields)) {
      blk.props.formFields.forEach((k: string) => keys.add(k));
    } else if (blk.type === 'TabGroup' && Array.isArray(blk.props?.tabs)) {
      const activeId = blk.props.activeTabId || blk.props.tabs[0]?.id;
      const tab = blk.props.tabs.find((t: any) => t.id === activeId) || blk.props.tabs[0];
      for (const sub of tab?.blocks || []) {
        if (sub.type === 'FormSection' && Array.isArray(sub.props?.formFields)) {
          sub.props.formFields.forEach((k: string) => keys.add(k));
        }
      }
    }
  }
  return Array.from(keys);
}

export function collectSubTableKeys(pg: PdeSchema): string[] {
  const keys: string[] = [];
  const scan = (blocks: PdeBlock[]) => {
    for (const blk of blocks || []) {
      if (blk.type === 'EditableSubTable') keys.push(blk.props?.subFieldKey || 'items');
      else if (blk.type === 'TabGroup') for (const tab of blk.props?.tabs || []) scan(tab?.blocks || []);
    }
  };
  scan(pg.blocks || []);
  return keys;
}

export function initScopedFormState(pg: PdeSchema, seedRow: Record<string, any>, extraParams?: Record<string, any>): Record<string, any> {
  const scoped: Record<string, any> = {};
  for (const k of collectFormKeys(pg)) scoped[k] = seedRow?.[k] ?? undefined;
  for (const sfk of collectSubTableKeys(pg)) {
    scoped[sfk] = Array.isArray(seedRow?.[sfk]) ? JSON.parse(JSON.stringify(seedRow[sfk])) : [];
  }
  if (extraParams) Object.assign(scoped, extraParams);
  return scoped;
}

export const getFieldObj = (pg: PdeSchema, key: string): EntityField | undefined =>
  pg.domainModel.entities[0]?.fields.find((f) => f.key === key);

export const getFieldLabel = (pg: PdeSchema, key: string): string =>
  getFieldObj(pg, key)?.label || key;

export const getActiveTabId = (blk: PdeBlock): string => {
  const tabs = blk.props?.tabs || [];
  return blk.props?.activeTabId || tabs[0]?.id || '';
};

export const getActiveTabBlocks = (blk: PdeBlock): PdeBlock[] => {
  const tabs = blk.props?.tabs || [];
  const activeId = getActiveTabId(blk);
  return tabs.find((t: any) => t.id === activeId)?.blocks || [];
};

export function resolveFieldDictOptions(pg: PdeSchema, fk: string, projectDicts?: ProjectDictItem[]): FieldOptionItem[] {
  const f = getFieldObj(pg, fk);
  if (f?.dictCode) {
    const dict = (projectDicts || []).find((d) => d.dict_code === f.dictCode);
    if (dict?.options?.length) return dict.options.map((o) => ({ label: o.label, value: o.value }));
  }
  if (f?.uiProps?.options?.length) return f.uiProps.options;
  return [
    { label: '标准选项A', value: '标准选项A' },
    { label: '特批选项B', value: '特批选项B' },
    { label: '企业级选项C', value: '企业级选项C' },
  ];
}

export function resolveDictTag(pg: PdeSchema, fk: string, rawVal: any, projectDicts?: ProjectDictItem[]) {
  const f = getFieldObj(pg, fk);
  if (!f?.dictCode) return undefined;
  const dict = (projectDicts || []).find((d) => d.dict_code === f.dictCode);
  const hit = dict?.options?.find((o) => String(o.value) === String(rawVal ?? ''));
  return hit ? { label: hit.label, color: hit.color } : undefined;
}

export function canReadField(field: EntityField | undefined, role: string, group: string): boolean {
  if (!field || role === 'admin') return true;
  const groups = field.permissions?.readGroups;
  return !groups?.length || groups.includes(group);
}

export function canWriteField(field: EntityField | undefined, role: string, group: string): boolean {
  if (!field) return true;
  if (role === 'readonly') return false;
  const groups = field.permissions?.writeGroups;
  return !groups?.length || groups.includes(group);
}

export function canSeeButton(btn: ActionButtonItem | undefined, role: string): boolean {
  const roles = btn?.permissions?.allowRoles;
  return !roles?.length || roles.includes(role);
}

export function pickBlockPayload(blk: any, sourceState: Record<string, any>): Record<string, any> {
  const fields: string[] = Array.isArray(blk?.props?.formFields) ? blk.props.formFields : Object.keys(sourceState);
  const picked: Record<string, any> = {};
  for (const fk of fields) picked[fk] = sourceState[fk] ?? null;
  return picked;
}

export function buildSubTablePayload(pg: PdeSchema, sourceState: Record<string, any>): Record<string, any> {
  const out: Record<string, any> = {};
  for (const sfk of collectSubTableKeys(pg)) out[sfk] = Array.isArray(sourceState[sfk]) ? sourceState[sfk] : [];
  return out;
}

export function refreshSubtableComputed(
  pg: PdeSchema,
  form: Record<string, any>,
  fs: Record<string, { visible: boolean; disabled: boolean; required: boolean }>,
  changedRows?: Record<string, any>[],
): void {
  const fields = pg.domainModel.entities[0]?.fields || [];
  const rowSets = Array.isArray(changedRows)
    ? [changedRows]
    : collectSubTableKeys(pg).map((k) => form[k]).filter((r) => Array.isArray(r));
  for (const rows of rowSets) recomputeSubtableRows(rows, fields);
  runComputedFields(fields, { formState: form, fieldStates: fs });
}
