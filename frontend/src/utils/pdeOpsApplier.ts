import { createBlockFromTemplate } from '../data/blockTemplates'
import type { BlockType, PdeBlock, PdeSchema } from '../types/pde'

export interface PdeOp {
  op: string
  [key: string]: any
}

export interface PdeHighlights {
  blockIds: string[]
  fieldKeys: string[]
  nodeIds: string[]
  pageIds: string[]
}

function validateBlocks(blocks: unknown, gridCols: number, scope: string): void {
  if (!Array.isArray(blocks)) throw new Error(`${scope} 必须是数组`)
  for (const item of blocks as PdeBlock[]) {
    if (!item || typeof item !== 'object' || !item.id || !item.type || !item.grid) {
      throw new Error(`${scope} 中存在缺少 id/type/grid 的区块`)
    }
    const { x, y, w, h } = item.grid
    if (
      typeof x !== 'number' ||
      typeof y !== 'number' ||
      typeof w !== 'number' ||
      typeof h !== 'number' ||
      x < 0 ||
      y < 0 ||
      w < 1 ||
      h < 1 ||
      x + w > gridCols
    ) {
      throw new Error(`区块 ${item.id} 网格越界 (x=${x}, y=${y}, w=${w}, h=${h}, gridCols=${gridCols})`)
    }
  }
}

const COMMON_FIELD_LABELS: Record<string, string> = {
  supplier: '供应商',
  supplier_name: '供应商名称',
  supplier_code: '供应商编码',
  supplier_encoding: '供应商编码',
  customer: '客户',
  customer_name: '客户名称',
  company: '公司名称',
  contact_name: '联系人',
  contact_phone: '联系电话',
  phone: '手机号',
  email: '邮箱',
  remark: '备注',
  status: '状态',
  create_time: '创建时间',
  update_time: '更新时间',
  amount: '金额',
  price: '单价',
  quantity: '数量',
  discount_rate: '折扣率',
  sap_supplier_code: 'SAP供应商编码',
  city_country: '城市/国家',
  supplier_company_name: '供应商公司名称',
  main_contact: '主要联系人',
  main_contact_phone: '主要联系人手机',
  company_address: '公司办公地址',
  office_address: '公司办公地址',
  is_related_party: '是否关联方',
  supplier_short_name: '供应商简称',
  enterprise_nature: '企业性质',
  company_type: '企业性质',
  established_date: '公司成立时间',
  registered_location: '注册所在地',
  postal_code: '公司办公地址邮编',
  registered_capital: '注册资金',
  taxpayer_qualification: '纳税人资格',
  tax_number: '税号',
  legal_representative: '法人代表',
  id_type: '证件类型',
  legal_rep_id_no: '法人代表身份证号',
  passport_no: '护照号',
  employee_count: '雇员人数',
  bank_name: '开户银行',
  bank_account: '开户银行账号',
  bank_address: '开户银行地址',
  business_scope: '经营范围',
  supplier_intro: '供应商介绍',
  main_customers: '主要客户',
  business_license_no: '营业执照号码',
  supplier_status: '供应商状态',
  is_internal_supplier: '是否内部供应商',
  is_purchase_supplier: '是否采购供应商',
  login_code: '登录编码',
  mobile: '手机',
  main_contact_email: '主要联系人邮箱',
  other_contact: '其他联系人',
  other_contact_phone: '其他联系人手机',
}

export function validatePdeSchema(cand: PdeSchema, orig: PdeSchema): PdeSchema {
  if (cand.$schema !== 'pde-spec-v1') throw new Error('破坏了 $schema === "pde-spec-v1"')
  if (!cand.meta || cand.meta.pageId !== orig.meta.pageId) throw new Error('不允许篡改 meta.pageId')
  const gridCols = cand.layout?.gridCols || orig.layout.gridCols || 12
  validateBlocks(cand.blocks, gridCols, 'blocks')
  if (cand.screenView && Array.isArray(cand.screenView.blocks)) {
    validateBlocks(cand.screenView.blocks, gridCols, 'screenView.blocks')
  }

  // 兜底联动：若 update_block 等操作直接修改了 columns/formFields/displayFields/filterFields，
  // 自动把缺失的字段 key 补齐到 domainModel.entities[0].fields，保证右侧「绑定字段」与「字段契约」始终同步
  const ent = cand.domainModel.entities[0]
  if (ent && Array.isArray(ent.fields)) {
    const existingKeys = new Set(ent.fields.map((f) => f.key))
    for (const blk of [...cand.blocks, ...(cand.screenView?.blocks || [])]) {
      for (const propKey of ['columns', 'formFields', 'displayFields', 'fields'] as const) {
        const arr = blk.props?.[propKey]
        if (!Array.isArray(arr)) continue
        for (const k of arr) {
          if (typeof k === 'string' && k && !existingKeys.has(k)) {
            existingKeys.add(k)
            ent.fields.push({
              key: k,
              label: COMMON_FIELD_LABELS[k] || k,
              type: 'string',
              required: false,
              sourceType: 'pending_confirm',
              statusState: 'pending_confirm',
              statusNote: '自动同步字段契约',
            })
          }
        }
      }
    }
  }
  return cand
}

const DATA_PROP_KEY: Partial<Record<BlockType, string>> = {
  DataTable: 'columns',
  FormSection: 'formFields',
  DetailCard: 'displayFields',
  FilterBar: 'fields',
}

function pushUnique(arr: unknown, key: string): string[] {
  const list = Array.isArray(arr) ? [...arr] : []
  if (!list.includes(key)) list.push(key)
  return list
}

function getActiveBlocks(page: PdeSchema): PdeBlock[] {
  return page.meta.pageKind === 'screen' ? page.screenView.blocks : page.blocks
}

export function computeHighlights(orig: PdeSchema, next: PdeSchema): PdeHighlights {
  const blockIds: string[] = []
  const fieldKeys: string[] = []
  const nodeIds: string[] = []

  const origFields = new Map((orig.domainModel.entities[0]?.fields || []).map((f) => [f.key, f]))
  for (const f of next.domainModel.entities[0]?.fields || []) {
    const prev = origFields.get(f.key)
    if (!prev || JSON.stringify(prev) !== JSON.stringify(f)) {
      fieldKeys.push(f.key)
    }
  }

  const origBlocks = new Map(orig.blocks.map((b) => [b.id, b]))
  for (const b of next.blocks) {
    const prev = origBlocks.get(b.id)
    if (!prev || JSON.stringify(prev) !== JSON.stringify(b)) {
      blockIds.push(b.id)
    }
  }

  const origScr = new Map((orig.screenView?.blocks || []).map((b) => [b.id, b]))
  for (const b of next.screenView?.blocks || []) {
    const prev = origScr.get(b.id)
    if (!prev || JSON.stringify(prev) !== JSON.stringify(b)) {
      blockIds.push(b.id)
    }
  }

  const origNodes = new Map((orig.workflow?.nodes || []).map((n) => [n.id, n]))
  for (const n of next.workflow?.nodes || []) {
    const prev = origNodes.get(n.id)
    if (!prev || JSON.stringify(prev) !== JSON.stringify(n)) {
      nodeIds.push(n.id)
    }
  }

  return { blockIds, fieldKeys, nodeIds, pageIds: [] }
}

export function diffPdeSchema(orig: PdeSchema, next: PdeSchema): string[] {
  const changes: string[] = []
  if (orig.meta.pageName !== next.meta.pageName) {
    changes.push(`页面名称: 「${orig.meta.pageName}」 → 「${next.meta.pageName}」`)
  }
  if (orig.meta.prdSummary !== next.meta.prdSummary) changes.push('更新了 PRD 概述')

  const origFields = orig.domainModel.entities[0]?.fields || []
  const nextFields = next.domainModel.entities[0]?.fields || []
  const origKeys = new Set(origFields.map((f) => f.key))
  const nextKeys = new Set(nextFields.map((f) => f.key))
  for (const f of nextFields) if (!origKeys.has(f.key)) changes.push(`+ 新增字段契约: ${f.label} (${f.key})`)
  for (const f of origFields) if (!nextKeys.has(f.key)) changes.push(`- 删除字段契约: ${f.label} (${f.key})`)

  const origMap = new Map(orig.blocks.map((b) => [b.id, b]))
  const nextMap = new Map(next.blocks.map((b) => [b.id, b]))
  for (const b of next.blocks) {
    const prev = origMap.get(b.id)
    if (!prev) {
      changes.push(`+ 新增区块: [${b.type}] ${b.title}`)
      continue
    }
    if (JSON.stringify(prev.grid) !== JSON.stringify(b.grid)) {
      changes.push(`~ 调整 [${b.type}] ${b.title} 网格: x=${b.grid.x}, y=${b.grid.y}, w=${b.grid.w}, h=${b.grid.h}`)
    }
    if (JSON.stringify(prev.props) !== JSON.stringify(b.props)) {
      changes.push(`~ 更新 [${b.type}] ${b.title} 绑定/配置`)
    }
  }
  for (const b of orig.blocks) if (!nextMap.has(b.id)) changes.push(`- 移除区块: [${b.type}] ${b.title}`)

  if (orig.screenView?.canvas?.theme !== next.screenView?.canvas?.theme) {
    changes.push(`~ 大屏主题: ${orig.screenView?.canvas?.theme} → ${next.screenView?.canvas?.theme}`)
  }
  if (
    orig.workflow?.nodes?.length !== next.workflow?.nodes?.length ||
    orig.workflow?.edges?.length !== next.workflow?.edges?.length
  ) {
    changes.push(
      `~ 审批流: 节点 ${orig.workflow.nodes.length}→${next.workflow.nodes.length}，连线 ${orig.workflow.edges.length}→${next.workflow.edges.length}`,
    )
  }
  return changes.length ? changes : ['已按 Ops 指令更新页面']
}

function upsertEntityField(
  ent: PdeSchema['domainModel']['entities'][number],
  raw: { key?: string; label?: string; fieldType?: string; type?: string; required?: boolean; searchable?: boolean; rule?: string; interaction?: string; sourceType?: any; externalSourceDesc?: string; apiSource?: any; computeSpec?: any; statusState?: any; statusNote?: string },
): string {
  const key = String(raw.key || `field_${Date.now().toString().slice(-4)}`).trim()
  const label = String(raw.label || COMMON_FIELD_LABELS[key] || key).trim()
  const existing = ent.fields.find((f) => f.key === key)
  if (existing) {
    if (raw.label && raw.label !== key) existing.label = label
    if (raw.fieldType || raw.type) existing.type = String(raw.fieldType || raw.type)
    if (raw.apiSource) existing.apiSource = raw.apiSource
    if (raw.computeSpec) existing.computeSpec = raw.computeSpec
  } else {
    ent.fields.push({
      key,
      label,
      type: raw.fieldType || raw.type || 'string',
      required: Boolean(raw.required),
      searchable: Boolean(raw.searchable),
      rule: raw.rule,
      interaction: raw.interaction || '由 AI 助手同步定义',
      sourceType: raw.sourceType || 'user_input',
      externalSourceDesc: raw.externalSourceDesc,
      apiSource: raw.apiSource,
      computeSpec: raw.computeSpec,
      statusState: raw.statusState || 'confirmed',
      statusNote: raw.statusNote || (raw.statusState === 'pending_confirm' ? '待确认' : '已确认'),
    })
  }
  return key
}

function applyPlacementReflow(
  blocks: PdeBlock[],
  target: PdeBlock,
  placement: string | undefined,
  anchorBlockId: string | undefined,
  isNew: boolean,
): void {
  const h = target.grid.h || 2
  const others = blocks.filter((b) => b.id !== target.id)

  if (placement === 'top') {
    const oldY = target.grid.y
    for (const b of others) {
      if (isNew || b.grid.y < oldY) {
        b.grid.y += h
      }
    }
    target.grid.x = 0
    target.grid.y = 0
    return
  }

  if ((placement === 'above' || placement === 'below') && anchorBlockId) {
    const anchor = others.find((b) => b.id === anchorBlockId)
    if (anchor) {
      const targetY = placement === 'above' ? anchor.grid.y : anchor.grid.y + anchor.grid.h
      for (const b of others) {
        if (b.grid.y >= targetY) {
          b.grid.y += h
        }
      }
      target.grid.y = targetY
      return
    }
  }

  if (placement === 'bottom' || isNew) {
    const maxY = others.reduce((m, b) => Math.max(m, b.grid.y + b.grid.h), 0)
    target.grid.y = maxY
  }
}

export function syncChildFieldsFromParent(
  parentPage: PdeSchema,
  childPage: PdeSchema,
): { nextPage: PdeSchema; addedKeys: string[]; changes: string[]; highlights: PdeHighlights } {
  const next = JSON.parse(JSON.stringify(childPage)) as PdeSchema
  const parentEnt = parentPage.domainModel.entities[0]
  const childEnt = next.domainModel.entities[0]
  if (!parentEnt || !childEnt) {
    return { nextPage: next, addedKeys: [], changes: ['父页或子页缺少领域实体'], highlights: { blockIds: [], fieldKeys: [], nodeIds: [], pageIds: [] } }
  }

  // 优先读取父页面 DataTable 的列作为同步源；若无表格则读取父页全部字段
  const parentTable = parentPage.blocks.find((b) => b.type === 'DataTable')
  const sourceKeys: string[] = Array.isArray(parentTable?.props?.columns) && parentTable.props.columns.length
    ? parentTable.props.columns
    : parentEnt.fields.map((f) => f.key)

  const childFieldMap = new Map(childEnt.fields.map((f) => [f.key, f]))
  const addedKeys: string[] = []

  for (const key of sourceKeys) {
    if (!childFieldMap.has(key)) {
      const pField = parentEnt.fields.find((f) => f.key === key)
      childEnt.fields.push(
        pField
          ? JSON.parse(JSON.stringify(pField))
          : { key, label: COMMON_FIELD_LABELS[key] || key, type: 'string', required: false, sourceType: 'user_input', statusState: 'confirmed', statusNote: '从父页同步' },
      )
      childFieldMap.set(key, childEnt.fields[childEnt.fields.length - 1])
      addedKeys.push(key)
    }
  }

  // 将子页尚未绑定的父页表格字段追加到子页核心数据区块（保留子页已有与额外字段）
  const changedBlockIds: string[] = []
  const targetBlocks = next.blocks.filter((b) => b.type === 'FormSection' || b.type === 'DataTable')
  for (const blk of targetBlocks) {
    const propKey = DATA_PROP_KEY[blk.type]!
    blk.props = blk.props || {}
    const existing: string[] = Array.isArray(blk.props[propKey]) ? [...blk.props[propKey]] : []
    let blockChanged = false
    for (const key of sourceKeys) {
      if (!existing.includes(key)) {
        existing.push(key)
        blockChanged = true
        if (!addedKeys.includes(key)) addedKeys.push(key)
      }
    }
    if (blockChanged) {
      blk.props[propKey] = existing
      changedBlockIds.push(blk.id)
    }
  }

  const changes = addedKeys.length
    ? addedKeys.map((k) => `+ 从父页同步新增字段: ${childFieldMap.get(k)?.label || k} (${k})`)
    : ['子页面已包含父页面表格全部字段，无需新增（原有与额外字段均已保留）']

  return {
    nextPage: next,
    addedKeys,
    changes,
    highlights: { blockIds: changedBlockIds, fieldKeys: addedKeys, nodeIds: [], pageIds: [] },
  }
}

export function applyPdeOps(
  currentPage: PdeSchema,
  ops: PdeOp[],
  selectedId: string,
): { nextPage: PdeSchema; changes: string[]; highlights: PdeHighlights } {
  const page = JSON.parse(JSON.stringify(currentPage)) as PdeSchema
  const ent = page.domainModel.entities[0]
  const blocks = getActiveBlocks(page)

  for (const op of ops) {
    switch (op.op) {
      case 'batch_add_fields': {
        if (!ent) throw new Error('当前页面缺少领域实体，无法批量添加字段')
        const list = Array.isArray(op.fields) ? op.fields : []
        const newKeys: string[] = []
        for (const item of list) {
          const fObj = typeof item === 'string' ? { key: item, label: item } : item
          if (fObj && typeof fObj === 'object') {
            newKeys.push(upsertEntityField(ent, fObj))
          }
        }
        const explicitIds: string[] = Array.isArray(op.blockIds)
          ? op.blockIds
          : op.blockId
            ? [op.blockId]
            : []
        let targets = blocks.filter((b) => explicitIds.includes(b.id) && DATA_PROP_KEY[b.type])
        if (!targets.length && selectedId) {
          targets = blocks.filter((b) => b.id === selectedId && DATA_PROP_KEY[b.type])
        }
        if (!targets.length) {
          targets = blocks.filter((b) => b.type === 'DataTable' || b.type === 'FormSection')
        }
        for (const blk of targets) {
          const propKey = DATA_PROP_KEY[blk.type]!
          blk.props = blk.props || {}
          if (op.replaceExisting) {
            blk.props[propKey] = Array.from(new Set(newKeys))
          } else {
            let cur = Array.isArray(blk.props[propKey]) ? [...blk.props[propKey]] : []
            for (const k of newKeys) cur = pushUnique(cur, k)
            blk.props[propKey] = cur
          }
        }
        break
      }

      case 'add_field': {
        if (!ent) throw new Error('当前页面缺少领域实体，无法添加字段')
        const key = upsertEntityField(ent, op as any)
        // 同步到目标区块：优先 blockIds；其次当前选中的数据区块；最后页面上的 DataTable/FormSection
        const explicitIds: string[] = Array.isArray(op.blockIds) ? op.blockIds : []
        let targets = blocks.filter((b) => explicitIds.includes(b.id) && DATA_PROP_KEY[b.type])
        if (!targets.length && selectedId) {
          targets = blocks.filter((b) => b.id === selectedId && DATA_PROP_KEY[b.type])
        }
        if (!targets.length) {
          targets = blocks.filter((b) => b.type === 'DataTable' || b.type === 'FormSection')
        }
        for (const blk of targets) {
          const propKey = DATA_PROP_KEY[blk.type]!
          blk.props = blk.props || {}
          blk.props[propKey] = pushUnique(blk.props[propKey], key)
        }
        break
      }

      case 'update_field': {
        if (!ent) break
        const target = ent.fields.find((f) => f.key === op.key)
        if (target && op.patch && typeof op.patch === 'object') {
          Object.assign(target, op.patch)
        }
        break
      }

      case 'update_field_events': {
        if (!ent) break
        const target = ent.fields.find((f) => f.key === op.key)
        if (!target) break
        const incoming = Array.isArray(op.events) ? op.events : []
        if (op.replaceExisting) {
          target.events = incoming
        } else {
          target.events = [...(target.events || []), ...incoming]
        }
        break
      }

      case 'update_button_action': {
        const target = blocks.find((b) => b.id === (op.blockId || selectedId))
        if (!target) break
        const list =
          target.type === 'DataTable'
            ? target.props?.rowActions || []
            : target.props?.buttons || []
        const btn = list.find((item: any) => item.id === op.buttonId || item.label === op.label)
        if (btn && op.actionConfig && typeof op.actionConfig === 'object') {
          btn.actionConfig = { ...(btn.actionConfig || {}), ...op.actionConfig }
          if (op.actionConfig.confirmText) btn.confirmRequired = true
        }
        break
      }

      case 'remove_field': {
        if (!ent) break
        ent.fields = ent.fields.filter((f) => f.key !== op.key)
        for (const blk of [...page.blocks, ...(page.screenView?.blocks || [])]) {
          const propKey = DATA_PROP_KEY[blk.type]
          if (propKey && Array.isArray(blk.props?.[propKey])) {
            blk.props[propKey] = blk.props[propKey].filter((k: string) => k !== op.key)
          }
        }
        break
      }

      case 'add_block': {
        const bType = (op.blockType || 'DetailCard') as BlockType
        const maxY = blocks.reduce((m, b) => Math.max(m, b.grid.y + b.grid.h), 0)
        const blk = createBlockFromTemplate(bType, typeof op.y === 'number' ? Math.max(0, op.y) : maxY, ent?.entityId || 'ent_default')
        if (op.title) blk.title = String(op.title)
        if (typeof op.w === 'number') blk.grid.w = Math.min(page.layout.gridCols || 12, Math.max(1, op.w))
        if (typeof op.h === 'number') blk.grid.h = Math.max(1, op.h)
        if (op.props && typeof op.props === 'object') blk.props = { ...blk.props, ...op.props }
        if (op.placement || typeof op.y !== 'number') {
          applyPlacementReflow(blocks, blk, op.placement || 'bottom', op.anchorBlockId, true)
        }
        if (op.placement === 'top') {
          blocks.unshift(blk)
        } else {
          blocks.push(blk)
        }
        break
      }

      case 'update_block_layout': {
        const blk = blocks.find((b) => b.id === (op.blockId || selectedId))
        if (!blk) throw new Error(`未找到目标区块: ${op.blockId || selectedId}`)
        if (op.title) blk.title = String(op.title)
        if (op.grid && typeof op.grid === 'object') blk.grid = { ...blk.grid, ...op.grid }
        if (op.placement) {
          applyPlacementReflow(blocks, blk, op.placement, op.anchorBlockId, false)
        }
        break
      }

      case 'unbind_field': {
        const blk = blocks.find((b) => b.id === (op.blockId || selectedId) && DATA_PROP_KEY[b.type])
        if (!blk) break
        const propKey = DATA_PROP_KEY[blk.type]!
        const removeKeys = new Set(Array.isArray(op.keys) ? op.keys : [op.key].filter(Boolean))
        if (Array.isArray(blk.props?.[propKey])) {
          blk.props[propKey] = blk.props[propKey].filter((k: string) => !removeKeys.has(k))
        }
        break
      }

      case 'remove_block': {
        const targetId = op.blockId || selectedId
        if (page.meta.pageKind === 'screen') {
          page.screenView.blocks = page.screenView.blocks.filter((b) => b.id !== targetId)
        } else {
          page.blocks = page.blocks.filter((b) => b.id !== targetId)
        }
        break
      }

      case 'add_button': {
        const target =
          blocks.find((b) => b.id === (op.blockId || selectedId) && (b.type === 'ButtonBar' || b.type === 'DataTable')) ||
          (op.columnKey || op.position === 'row'
            ? blocks.find((b) => b.type === 'DataTable')
            : blocks.find((b) => b.type === 'ButtonBar') || blocks.find((b) => b.type === 'DataTable'))
        if (!target) throw new Error('当前页面未找到 ButtonBar 或 DataTable 区块')
        target.props = target.props || {}
        const newBtn = {
          id: `btn_${Date.now().toString().slice(-4)}_${Math.floor(Math.random() * 90 + 10)}`,
          label: String(op.label || '新按钮'),
          variant: op.variant || (target.type === 'DataTable' ? 'default' : 'primary'),
          interaction: String(op.interaction || ''),
          targetApi: op.targetApi || '',
          confirmRequired: Boolean(op.confirmRequired),
          ...(op.actionConfig ? { actionConfig: op.actionConfig } : {}),
        }
        if (target.type === 'DataTable') {
          if (op.columnKey) {
            target.props.columnButtons = target.props.columnButtons || {}
            const list = Array.isArray(target.props.columnButtons[op.columnKey])
              ? target.props.columnButtons[op.columnKey]
              : []
            list.push(newBtn)
            target.props.columnButtons[op.columnKey] = list
          } else {
            target.props.rowActions = Array.isArray(target.props.rowActions) ? target.props.rowActions : []
            target.props.rowActions.push(newBtn)
          }
        } else {
          target.props.buttons = Array.isArray(target.props.buttons) ? target.props.buttons : []
          target.props.buttons.push(newBtn)
        }
        break
      }

      case 'remove_button': {
        const target =
          blocks.find((b) => b.id === (op.blockId || selectedId) && (b.type === 'ButtonBar' || b.type === 'DataTable')) ||
          blocks.find((b) => b.type === 'ButtonBar')
        if (target?.type === 'DataTable') {
          if (op.columnKey && Array.isArray(target.props?.columnButtons?.[op.columnKey])) {
            target.props.columnButtons[op.columnKey] = target.props.columnButtons[op.columnKey].filter(
              (btn: any) => btn.id !== op.buttonId && btn.label !== op.label,
            )
          } else if (Array.isArray(target.props?.rowActions)) {
            target.props.rowActions = target.props.rowActions.filter(
              (btn: any) => btn.id !== op.buttonId && btn.label !== op.label,
            )
          }
        } else if (target && Array.isArray(target.props?.buttons)) {
          target.props.buttons = target.props.buttons.filter(
            (btn: any) => btn.id !== op.buttonId && btn.label !== op.label,
          )
        }
        break
      }

      case 'flow_op': {
        if (op.action === 'add_node' && op.node) {
          const id = op.node.id || `wf_node_${Date.now().toString().slice(-4)}`
          const maxX = page.workflow.nodes.reduce((m, n) => Math.max(m, n.position.x), 0)
          page.workflow.nodes.push({
            id,
            type: op.node.type || 'approval',
            title: op.node.title || '新增节点',
            position: op.node.position || { x: Math.min(maxX + 180, 680), y: 140 },
            config: op.node.config || {},
          })
        } else if (op.action === 'update_node') {
          const nid = op.nodeId || selectedId
          const target = page.workflow.nodes.find((n) => n.id === nid)
          if (target && op.patch && typeof op.patch === 'object') {
            if (op.patch.title) target.title = String(op.patch.title)
            if (op.patch.type) target.type = op.patch.type
            if (op.patch.position) target.position = { ...target.position, ...op.patch.position }
            if (op.patch.config) target.config = { ...target.config, ...op.patch.config }
          }
        } else if (op.action === 'remove_node' && op.nodeId) {
          page.workflow.nodes = page.workflow.nodes.filter((n) => n.id !== op.nodeId)
          page.workflow.edges = page.workflow.edges.filter(
            (e) => e.source !== op.nodeId && e.target !== op.nodeId,
          )
        } else if (op.action === 'add_edge' && op.source && op.target) {
          page.workflow.edges.push({
            id: `e_${Date.now().toString().slice(-4)}_${Math.floor(Math.random() * 90 + 10)}`,
            source: op.source,
            target: op.target,
            label: op.label || '',
          })
        } else if (op.action === 'remove_edge' && op.edgeId) {
          page.workflow.edges = page.workflow.edges.filter((e) => e.id !== op.edgeId)
        } else if (op.action === 'set_workflow' && Array.isArray(op.nodes)) {
          if (op.name) page.workflow.name = String(op.name)
          const rawEdges = Array.isArray(op.edges) ? op.edges : []
          const edges = rawEdges.map((e: any, idx: number) => ({
            id: e.id || `e_${idx + 1}`,
            source: String(e.source),
            target: String(e.target),
            label: String(e.label || ''),
          }))
          // 自动横向分层排布未指定坐标的节点
          const depthMap = new Map<string, number>()
          const starts = op.nodes.filter((n: any) => n.type === 'start')
          const queue: Array<{ id: string; d: number }> = (starts.length ? starts : op.nodes.slice(0, 1)).map((n: any) => ({ id: n.id, d: 0 }))
          while (queue.length) {
            const cur = queue.shift()!
            if (depthMap.has(cur.id)) continue
            depthMap.set(cur.id, cur.d)
            for (const e of edges) {
              if (e.source === cur.id && !depthMap.has(e.target)) {
                queue.push({ id: e.target, d: cur.d + 1 })
              }
            }
          }
          const colCounts = new Map<number, number>()
          page.workflow.nodes = op.nodes.map((n: any, idx: number) => {
            const d = depthMap.get(n.id) ?? idx
            const row = colCounts.get(d) ?? 0
            colCounts.set(d, row + 1)
            return {
              id: String(n.id || `wf_${idx + 1}`),
              type: n.type || 'approval',
              title: String(n.title || '节点'),
              position: n.position && typeof n.position.x === 'number' ? n.position : { x: 40 + d * 210, y: 60 + row * 120 },
              config: n.config || {},
            }
          })
          page.workflow.edges = edges
        }
        break
      }

      case 'update_meta': {
        if (op.pageName) page.meta.pageName = String(op.pageName)
        if (op.prdSummary !== undefined) page.meta.prdSummary = String(op.prdSummary)
        if (op.version) page.meta.version = String(op.version)
        if (op.screenTheme) page.screenView.canvas.theme = String(op.screenTheme)
        if (op.screenSize && typeof op.screenSize === 'object') {
          page.screenView.canvas = { ...page.screenView.canvas, ...op.screenSize }
        }
        break
      }

      default:
        throw new Error(`不支持的操作类型: ${op.op}`)
    }
  }

  const nextPage = validatePdeSchema(page, currentPage)
  const changes = diffPdeSchema(currentPage, nextPage)
  const highlights = computeHighlights(currentPage, nextPage)
  return { nextPage, changes, highlights }
}
