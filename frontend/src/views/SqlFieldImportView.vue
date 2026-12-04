<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { listPdePages, listPdeProjects, savePdePage } from '../api/pdeClient'
import { defaultPages } from '../data/defaultPages'
import type { EntityField, PdePageRecord, PdeProjectItem, PdeSchema, UiComponentType } from '../types/pde'

const props = defineProps<{ token: string; role: string; activeProjectId: string }>()
const emit = defineEmits<{ openStudio: [payload: { projectId: string; pageId: string }] }>()

interface ParsedSqlField extends EntityField {
  selected: boolean
}

const SAMPLE_SQL = `CREATE TABLE supplier_negative_apply (
  id BIGINT PRIMARY KEY COMMENT '主键ID',
  title VARCHAR(120) NOT NULL COMMENT '标题',
  purchase_org VARCHAR(64) NOT NULL COMMENT '采购组织',
  purchase_group VARCHAR(64) NOT NULL COMMENT '采购组',
  material_category VARCHAR(64) NOT NULL COMMENT '物料类别',
  supplier_relation VARCHAR(32) NOT NULL COMMENT '供应商关系',
  is_negative TINYINT(1) NOT NULL COMMENT '是否纳入负面清单',
  apply_reason TEXT NOT NULL COMMENT '申请原因',
  apply_amount DECIMAL(14,2) COMMENT '申请金额',
  create_time DATETIME NOT NULL COMMENT '创建时间'
) COMMENT='供应商负面清单申请表';`

const projects = ref<PdeProjectItem[]>([])
const targetProjectId = ref('')
const pages = ref<PdePageRecord[]>([])
const targetPageId = ref('__new__')
const newPageName = ref('SQL 导入页面')
const newPageKind = ref<'admin' | 'form'>('admin')
const sqlText = ref(SAMPLE_SQL)
const parsedFields = ref<ParsedSqlField[]>([])
const parsedTableName = ref('')
const parsedTableTitle = ref('')
const saving = ref(false)
const statusMsg = ref('')
const alsoBindBlocks = ref(true)

const selectedCount = computed(() => parsedFields.value.filter((f) => f.selected).length)

function inferTypeAndComp(sqlType: string): { type: string; uiComponent: UiComponentType } {
  const t = sqlType.toLowerCase()
  if (t.includes('tinyint(1)') || t.includes('bool') || t.includes('bit')) {
    return { type: 'enum', uiComponent: 'switch' }
  }
  if (t.includes('decimal') || t.includes('numeric') || t.includes('float') || t.includes('double') || t.includes('int')) {
    return { type: 'decimal', uiComponent: 'number' }
  }
  if (t.includes('date') || t.includes('time')) {
    return { type: 'date', uiComponent: 'date' }
  }
  if (t.includes('text') || t.includes('clob') || t.includes('json')) {
    return { type: 'string', uiComponent: 'textarea' }
  }
  if (t.includes('enum')) {
    return { type: 'enum', uiComponent: 'select' }
  }
  return { type: 'string', uiComponent: 'input' }
}

function parseSqlDdl() {
  const raw = sqlText.value.trim()
  if (!raw) return
  statusMsg.value = ''

  const tblMatch = raw.match(/CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`"']?([a-zA-Z0-9_.]+)[`"']?/i)
  parsedTableName.value = tblMatch ? tblMatch[1].split('.').pop() || 'custom_table' : 'custom_table'
  const tblComment = raw.match(/\)\s*(?:ENGINE\s*=[^;]+)?COMMENT\s*=?\s*['"]([^'"]+)['"]/i)
  parsedTableTitle.value = tblComment ? tblComment[1] : parsedTableName.value
  if (targetPageId.value === '__new__' && tblComment) newPageName.value = tblComment[1]

  const bodyStart = raw.indexOf('(')
  const bodyEnd = raw.lastIndexOf(')')
  const body = bodyStart !== -1 && bodyEnd > bodyStart ? raw.slice(bodyStart + 1, bodyEnd) : raw

  const fields: ParsedSqlField[] = []
  const lines = body.split(/,\s*\n|\n/)
  for (const rawLine of lines) {
    const ln = rawLine.trim().replace(/,$/, '')
    if (!ln || ln.startsWith('--') || ln.startsWith('/*')) continue
    if (/^(PRIMARY|UNIQUE|KEY|INDEX|CONSTRAINT|FOREIGN)\b/i.test(ln)) continue

    // 1. 尝试解析标准 SQL DDL 列：col_name TYPE(...) [NOT NULL] [COMMENT '...']
    const colMatch = ln.match(/^[`"']?([a-zA-Z0-9_]+)[`"']?\s+([a-zA-Z0-9_]+(?:\([^)]*\))?)(.*)$/i)
    if (colMatch) {
      const key = colMatch[1]
      const sqlType = colMatch[2]
      const rest = colMatch[3] || ''
      const cmtMatch = rest.match(/COMMENT\s+['"]([^'"]+)['"]/i)
      const label = cmtMatch ? cmtMatch[1] : key
      const required = /\bNOT\s+NULL\b/i.test(rest)
      const { type, uiComponent } = inferTypeAndComp(sqlType)
      fields.push({
        key,
        label,
        type,
        uiComponent,
        required,
        sourceType: 'user_input',
        statusState: 'confirmed',
        statusNote: `SQL: ${sqlType}`,
        interaction: `由 SQL 列 ${key} (${sqlType}) 导入`,
        selected: key.toLowerCase() !== 'id',
      })
      continue
    }

    // 2. 兜底解析制表符/空格分隔的表格文本：col_name  中文名  类型
    const parts = ln.split(/\t+|\s{2,}/).map((s) => s.trim()).filter(Boolean)
    if (parts.length >= 2) {
      const key = parts[0]
      const label = parts[1]
      const { type, uiComponent } = inferTypeAndComp(parts[2] || 'varchar')
      fields.push({
        key,
        label,
        type,
        uiComponent,
        required: false,
        sourceType: 'user_input',
        statusState: 'confirmed',
        statusNote: '表格文本导入',
        selected: true,
      })
    }
  }

  parsedFields.value = fields
  statusMsg.value = fields.length ? `成功解析 ${fields.length} 个字段` : '未识别到有效字段，请检查 SQL 格式'
}

async function loadProjects() {
  projects.value = await listPdeProjects(props.token)
  targetProjectId.value =
    projects.value.find((p) => p.id === props.activeProjectId)?.id || projects.value[0]?.id || ''
  if (targetProjectId.value) await loadPages()
  parseSqlDdl()
}

async function loadPages() {
  if (!targetProjectId.value) return
  pages.value = await listPdePages(props.token, targetProjectId.value)
}

async function importToPage() {
  if (!targetProjectId.value || props.role === 'readonly') return
  const chosen: EntityField[] = parsedFields.value
    .filter((f) => f.selected)
    .map(({ selected: _, ...rest }) => rest)
  if (!chosen.length) {
    statusMsg.value = '请至少勾选一个要导入的字段'
    return
  }

  saving.value = true
  try {
    let targetSchema: PdeSchema
    if (targetPageId.value === '__new__') {
      const tpl = defaultPages.find((d) => d.meta.pageKind === newPageKind.value) || defaultPages[0]
      targetSchema = JSON.parse(JSON.stringify(tpl)) as PdeSchema
      const pid = `page_sql_${Date.now().toString().slice(-5)}`
      const entId = `ent_${parsedTableName.value || pid}`
      targetSchema.meta.pageId = pid
      targetSchema.meta.pageName = newPageName.value.trim() || parsedTableTitle.value || 'SQL 导入页面'
      targetSchema.meta.pageKind = newPageKind.value
      targetSchema.meta.routePath = `/sql/${pid.slice(-5)}`
      targetSchema.meta.version = '1.0.0'
      targetSchema.meta.prdSummary = `由 SQL 表 ${parsedTableName.value} 导入生成`
      targetSchema.domainModel.entities = [{
        entityId: entId,
        name: parsedTableTitle.value || parsedTableName.value,
        tableName: parsedTableName.value || 'custom_table',
        fields: chosen,
      }]
      const keys = chosen.map((f) => f.key)
      for (const blk of targetSchema.blocks) {
        blk.bindEntity = entId
        if (blk.type === 'DataTable') blk.props.columns = [...keys]
        if (blk.type === 'FormSection') blk.props.formFields = [...keys]
      }
      await savePdePage(props.token, targetProjectId.value, targetSchema, pages.value.length * 10)
    } else {
      const existingRec = pages.value.find((p) => p.page_id === targetPageId.value)
      if (!existingRec) throw new Error('目标页面不存在')
      targetSchema = JSON.parse(JSON.stringify(existingRec.schema_json)) as PdeSchema
      const ent = targetSchema.domainModel.entities[0]
      const existingKeys = new Set(ent.fields.map((f) => f.key))
      const addedKeys: string[] = []
      for (const f of chosen) {
        if (!existingKeys.has(f.key)) {
          ent.fields.push(f)
          existingKeys.add(f.key)
        }
        addedKeys.push(f.key)
      }
      if (alsoBindBlocks.value) {
        for (const blk of targetSchema.blocks) {
          if (blk.type === 'DataTable') {
            blk.props.columns = Array.from(new Set([...(blk.props.columns || []), ...addedKeys]))
          }
          if (blk.type === 'FormSection') {
            blk.props.formFields = Array.from(new Set([...(blk.props.formFields || []), ...addedKeys]))
          }
        }
      }
      await savePdePage(props.token, targetProjectId.value, targetSchema, existingRec.sort_order)
    }
    emit('openStudio', { projectId: targetProjectId.value, pageId: targetSchema.meta.pageId })
  } catch (err) {
    statusMsg.value = err instanceof Error ? err.message : '导入失败'
  } finally {
    saving.value = false
  }
}

onMounted(loadProjects)
</script>

<template>
  <div class="sql-page">
    <div class="page-head">
      <div>
        <h2>🗄️ SQL 表结构字段录入</h2>
        <p class="sub">粘贴一大段 SQL `CREATE TABLE` DDL（支持 MySQL/PG COMMENT 注释与 NOT NULL 识别）或表格列文本，一键解析为 PDE 字段契约并导入页面。</p>
      </div>
    </div>

    <div class="split-grid">
      <section class="card">
        <div class="form-row">
          <label>SQL DDL / 表结构文本</label>
          <textarea v-model="sqlText" class="sql-area" rows="16" placeholder="粘贴 CREATE TABLE ... SQL 语句..."></textarea>
        </div>
        <button class="btn btn-primary" @click="parseSqlDdl">解析 SQL 字段</button>
      </section>

      <section class="card">
        <div class="target-bar">
          <div class="form-row">
            <label>目标项目</label>
            <select v-model="targetProjectId" class="inp" @change="loadPages">
              <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
            </select>
          </div>
          <div class="form-row">
            <label>导入到页面</label>
            <select v-model="targetPageId" class="inp">
              <option value="__new__">+ 新建独立页面</option>
              <option v-for="pg in pages" :key="pg.page_id" :value="pg.page_id">追加到: {{ pg.page_name }}</option>
            </select>
          </div>
          <template v-if="targetPageId === '__new__'">
            <div class="form-row">
              <label>新页面名称</label>
              <input v-model="newPageName" class="inp" />
            </div>
            <div class="form-row">
              <label>页面类型</label>
              <select v-model="newPageKind" class="inp">
                <option value="admin">中后台列表页</option>
                <option value="form">表单录入页</option>
              </select>
            </div>
          </template>
        </div>

        <div class="preview-head">
          <span>解析结果：表 <code>{{ parsedTableName || '-' }}</code> · 已选 {{ selectedCount }}/{{ parsedFields.length }} 个字段</span>
          <div class="sql-ops">
            <label v-if="targetPageId !== '__new__'" class="chk-bind"><input v-model="alsoBindBlocks" type="checkbox" />同时绑定到表格/表单</label>
            <button type="button" class="mini-op" @click="parsedFields.forEach(f => f.selected = true)">全选</button>
            <button type="button" class="mini-op" @click="parsedFields.forEach(f => f.selected = false)">清空</button>
            <span v-if="statusMsg" class="status-txt">{{ statusMsg }}</span>
          </div>
        </div>

        <div class="tbl-wrap">
          <table class="spec-tbl">
            <thead>
              <tr><th>选</th><th>字段 Key</th><th>中文名</th><th>类型</th><th>组件类型</th><th>必填</th><th>自定义说明</th></tr>
            </thead>
            <tbody>
              <tr v-for="f in parsedFields" :key="f.key">
                <td><input v-model="f.selected" type="checkbox" /></td>
                <td><code>{{ f.key }}</code></td>
                <td><input v-model="f.label" class="cell-inp" /></td>
                <td>{{ f.type }}</td>
                <td>
                  <select v-model="f.uiComponent" class="cell-inp">
                    <option value="input">单行输入</option>
                    <option value="textarea">多行文本</option>
                    <option value="select">下拉选择</option>
                    <option value="number">数字</option>
                    <option value="date">日期</option>
                    <option value="upload">上传</option>
                    <option value="switch">开关</option>
                    <option value="custom">自定义</option>
                  </select>
                </td>
                <td><input v-model="f.required" type="checkbox" /></td>
                <td><input v-model="f.customNote" class="cell-inp" placeholder="自定义说明..." /></td>
              </tr>
            </tbody>
          </table>
        </div>

        <button class="btn btn-primary" :disabled="!selectedCount || saving || role === 'readonly'" @click="importToPage">
          {{ saving ? '导入保存中...' : '确认导入并进入工作台 ↗' }}
        </button>
      </section>
    </div>
  </div>
</template>

<style scoped>
.sql-page { display: flex; flex-direction: column; gap: 16px; }
.page-head h2 { margin: 0; font-size: 18px; }
.sub { margin: 4px 0 0; font-size: 13px; color: var(--muted); }
.split-grid { display: grid; grid-template-columns: 440px 1fr; gap: 16px; align-items: start; }
.card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; display: flex; flex-direction: column; gap: 12px; }
.form-row { display: flex; flex-direction: column; gap: 4px; font-size: 12px; }
.form-row label { font-weight: 600; color: #334155; }
.sql-area { width: 100%; font-family: monospace; font-size: 12px; padding: 10px; border: 1px solid var(--border); border-radius: 8px; background: #0f172a; color: #e2e8f0; }
.inp { padding: 6px 8px; border: 1px solid var(--border); border-radius: 6px; font-size: 12px; }
.target-bar { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; }
.preview-head { display: flex; justify-content: space-between; align-items: center; font-size: 12px; }
.status-txt { color: var(--primary); font-weight: 600; }
.sql-ops { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.chk-bind { display: flex; align-items: center; gap: 4px; font-size: 11px; }
.mini-op { border: 1px solid #cbd5e1; background: #fff; border-radius: 4px; padding: 2px 7px; font-size: 11px; cursor: pointer; }
.tbl-wrap { max-height: 360px; overflow: auto; border: 1px solid #e2e8f0; border-radius: 8px; }
.spec-tbl { width: 100%; border-collapse: collapse; font-size: 12px; }
.spec-tbl th, .spec-tbl td { border-bottom: 1px solid #e2e8f0; padding: 6px 8px; text-align: left; }
.spec-tbl th { background: #f1f5f9; position: sticky; top: 0; }
.cell-inp { width: 100%; padding: 3px 6px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 11px; }
</style>
