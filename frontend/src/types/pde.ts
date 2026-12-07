export type PageKind = 'admin' | 'form' | 'flow' | 'screen';
export type BlockType =
  | 'FilterBar'
  | 'DataTable'
  | 'DetailCard'
  | 'FormSection'
  | 'ButtonBar'
  | 'StatCards'
  | 'ChartPanel'
  | 'StepFlow'
  | 'TabGroup'
  | 'EditableSubTable';

/** 006a1: 主子表行内编辑区块 props 契约（默认 subFieldKey: 'items'）。 */
export interface EditableSubTableProps {
  subFieldKey: string;
  subEntityId?: string;
  columns: string[];
  allowAdd?: boolean;
  allowDelete?: boolean;
}

export type FieldSourceType = 'user_input' | 'external_api' | 'pending_confirm' | 'computed';
export type UiComponentType =
  | 'input'
  | 'textarea'
  | 'number'
  | 'select'
  | 'multi_select'
  | 'cascader'
  | 'tree_select'
  | 'radio'
  | 'checkbox'
  | 'switch'
  | 'slider'
  | 'rate'
  | 'color'
  | 'date'
  | 'daterange'
  | 'datetime'
  | 'datetimerange'
  | 'time'
  | 'upload'
  | 'custom'
  | 'relation_picker';

export interface FieldOptionItem {
  label: string;
  value: string | number | boolean;
  children?: FieldOptionItem[];
}

export interface UiComponentProps {
  placeholder?: string;
  min?: number;
  max?: number;
  step?: number;
  precision?: number;
  controlsPosition?: 'right' | '';
  rangeSeparator?: string;
  startPlaceholder?: string;
  endPlaceholder?: string;
  valueFormat?: string;
  activeText?: string;
  inactiveText?: string;
  options?: FieldOptionItem[];
  multiple?: boolean;
  filterable?: boolean;
  clearable?: boolean;
  accept?: string;
  limit?: number;
  /** 006b: relation_picker 关联主数据目标表（如 customer/supplier）。 */
  relationTargetTable?: string;
  /** 006b: 回填取值字段（缺省 id）。 */
  relationValueField?: string;
  /** 006b: 展示字段（缺省 name）。 */
  relationDisplayField?: string;
  /** 006b: 选中后按 { 目标行字段: 表单回填字段 } 回填其他关联属性。 */
  backfillMap?: Record<string, string>;
}
export type FieldStatusState = 'confirmed' | 'pending_api' | 'pending_confirm' | 'deprecated';

export interface GridRect {
  x: number;
  y: number;
  w: number;
  h: number;
}


export type FieldTriggerType = 'onChange' | 'onBlur' | 'onEnter';

export type FieldEventAction =
  | { type: 'setFieldValue'; target: string; value: any }
  | { type: 'compute'; target: string; expr: string }
  | {
      type: 'setFieldState';
      target: string;
      visible?: boolean;
      disabled?: boolean;
      required?: boolean;
    }
  | { type: 'reloadOptions'; target: string; paramKey?: string }
  | { type: 'triggerSearch' };

export interface FieldEventRule {
  id: string;
  trigger: FieldTriggerType;
  condition?: string;
  actions: FieldEventAction[];
  description?: string;
}

export type ButtonActionType =
  | 'navigate'
  | 'openModal'
  | 'apiRequest'
  | 'uiAction'
  | 'hook';

export type PageOpenMode = 'create' | 'edit' | 'view';

export interface ButtonActionConfig {
  actionType: ButtonActionType;
  targetPageKey?: string;
  pageMode?: PageOpenMode;
  paramMapping?: Record<string, string>;
  apiMethod?: 'GET' | 'POST' | 'PUT' | 'DELETE';
  apiUrl?: string;
  confirmText?: string;
  payloadMode?: 'form' | 'rowId' | 'selectedIds';
  onSuccessAction?: 'reloadTable' | 'closeModal' | 'reloadAndClose';
  uiCommand?: 'resetForm' | 'toggleAdvancedSearch' | 'copyField' | 'exportStream';
  uiCommandTarget?: string;
  onClickHook?: string;
  hookSignatureHint?: string;
}

/** 008b1: 字段级 RBAC 权限（按分组裁剪可看/可改；空 = 不限制，向后兼容）。 */
export interface FieldPermissionSpec {
  readGroups?: string[];
  writeGroups?: string[];
}

/** 008b1: 按钮级 RBAC 权限（角色/分组白名单与权限点编码，如 order:approve）。 */
export interface ButtonPermissionSpec {
  allowRoles?: string[];
  allowGroups?: string[];
  permissionCode?: string;
}

export interface ActionButtonItem {
  id: string;
  label: string;
  variant: 'primary' | 'default' | 'danger' | 'ghost';
  interaction: string;
  targetApi?: string;
  confirmRequired?: boolean;
  actionConfig?: ButtonActionConfig;
  /** 007a: 可见状态 value 列表（空/缺省 = 所有状态可见）。 */
  visibleWhenStatus?: string[];
  /** 008b1: 按钮级 RBAC 权限（allowRoles 白名单与 permissionCode 权限点）。 */
  permissions?: ButtonPermissionSpec;
}

export interface ApiSourceSpec {
  method: 'GET' | 'POST';
  endpoint: string;
  valuePath?: string;
  trigger?: 'on_load' | 'on_search' | 'on_change';
  dependsOn?: string[];
  readonly?: boolean;
}

export interface ComputeSpec {
  expression: string;
  dependsOn: string[];
  precision?: number;
  readonly?: boolean;
}

export interface EntityField {
  key: string;
  label: string;
  type: string;
  group?: string;
  uiComponent?: UiComponentType;
  uiProps?: UiComponentProps;
  dictCode?: string;
  customNote?: string;
  required?: boolean;
  editableOnCreateOnly?: boolean;
  searchable?: boolean;
  rule?: string;
  interaction?: string;
  sourceType?: FieldSourceType;
  externalSourceDesc?: string;
  apiSource?: ApiSourceSpec;
  computeSpec?: ComputeSpec;
  statusState?: FieldStatusState;
  statusNote?: string;
  events?: FieldEventRule[];
  /** 008b1: 字段级 RBAC 权限（readGroups 可看 / writeGroups 可改；空 = 不限制）。 */
  permissions?: FieldPermissionSpec;
}

export interface PdeBlock {
  id: string;
  type: BlockType;
  title: string;
  grid: GridRect;
  bindEntity?: string;
  props: Record<string, any>;
}

export interface WorkflowNode {
  id: string;
  type: 'start' | 'condition' | 'approval' | 'end';
  title: string;
  position: { x: number; y: number };
  config: Record<string, any>;
}

export interface WorkflowEdge {
  id: string;
  source: string;
  target: string;
  label?: string;
}

export interface PdeSchema {
  $schema: 'pde-spec-v1';
  meta: {
    projectId: string;
    pageId: string;
    parentPageId?: string;
    hidden?: boolean;
    mergedIntoPageId?: string;
    pageName: string;
    pageKind: PageKind;
    routePath: string;
    version: string;
    prdSummary: string;
    /** 007a: 绑定的审批流页面 pageId（admin/form 页绑定同项目 flow 页）。 */
    boundWorkflowPageId?: string;
    /** 008b1: 页面级 RBAC 门禁（可访问角色/分组白名单；空 = 不限制）。 */
    permissions?: { allowRoles?: string[]; allowGroups?: string[] };
  };
  domainModel: {
    entities: Array<{
      entityId: string;
      name: string;
      tableName: string;
      fields: EntityField[];
    }>;
  };
  layout: { gridCols: number; rowHeight: number; gap: number };
  blocks: PdeBlock[];
  workflow: {
    workflowId: string;
    name: string;
    nodes: WorkflowNode[];
    edges: WorkflowEdge[];
  };
  screenView: {
    screenId: string;
    title: string;
    canvas: { width: number; height: number; theme: string };
    blocks: PdeBlock[];
  };
  mockData: Record<string, Record<string, any>[]>;
}

export interface PdeProjectItem {
  id: string;
  project_code: string;
  name: string;
  description: string;
  owner_id?: string | null;
  page_count?: number;
  created_at?: string;
  updated_at?: string;
}

export interface PdePageRecord {
  id: string;
  project_id: string;
  page_id: string;
  parent_page_id?: string | null;
  page_name: string;
  page_kind: PageKind;
  route_path: string;
  version: string;
  prd_summary: string;
  schema_json: PdeSchema;
  sort_order: number;
  created_at?: string;
  updated_at?: string;
}

export interface PdeVersionItem {
  id: string;
  project_id: string;
  page_id: string;
  version: string;
  note: string;
  schema_json: PdeSchema;
  created_at: string;
}
