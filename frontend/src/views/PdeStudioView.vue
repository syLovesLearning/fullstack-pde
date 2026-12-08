<template>
  <div class="pde-studio" @click="showBlockPicker = false">
    <StudioErrorBoundary>
      <DemoPreviewModal v-if="showDemoModal" :current-page="currentPage" :all-pages="pages" :project-dicts="projectDicts" :role="role" @close="showDemoModal = false" @sync-mock-data="handleSyncMockData" />
      <CodegenPreviewModal v-if="showCodegenModal" :token="token" :current-page="currentPage" :all-pages="pages" :project-dicts="projectDicts" @close="showCodegenModal = false" />
      <VersionDiffModal v-if="showVersionModal" :current-page="currentPage" :all-pages="pages" :versions="versions" :role="role" @close="showVersionModal = false" @create-snapshot="handleCreateSnapshot" @rollback="handleRollback" @apply-patched-schema="handleApplyPatchedSchema" />
      <ReverseSyncModal
        v-if="showReverseSyncModal"
        :token="token"
        :current-page="currentPage"
        :all-pages="pages"
        :role="role"
        @close="showReverseSyncModal = false"
        @hooks-loaded="handleHooksLoaded"
        @apply-local-schema="handleApplyLocalSchema"
      />
      <PermissionMatrixModal v-if="showPermMatrixModal" :page="currentPage" :role="role" @close="showPermMatrixModal = false" />
      <AiModulePlannerModal
        v-if="showAiPlannerModal"
        :token="token"
        :project-id="currentProjectId"
        :role="role"
        @close="showAiPlannerModal = false"
        @committed="handleAiModuleCommitted"
      />
    </StudioErrorBoundary>
    <PageMenuSidebar
      v-show="!leftSidebarCollapsed"
      :pages="pages"
      :active-page-id="activePageId"
      :highlight-page-ids="aiHighlights.pageIds"
      :token="token"
      :project-id="currentProjectId"
      :role="role"
      @dicts-updated="(list) => (projectDicts = list)"
      @select="selectPage"
      @remove="removePage"
      @create="createPage"
      @duplicate="duplicatePage"
      @merge-tabs="mergePagesAsTabs"
      @generated-page="handleGeneratedRelationPage"
    />

    <div class="main-area" @click="showToolsMenu = false">
      <header class="studio-topbar">
        <div class="left-info">
          <button
            class="sidebar-toggle-btn"
            @click.stop="leftSidebarCollapsed = !leftSidebarCollapsed"
          >
            {{ leftSidebarCollapsed ? '» 页面树' : '« 收起' }}
          </button>
          <select
            v-if="projects.length"
            class="proj-sel"
            :value="currentProjectId"
            @change="switchProject(($event.target as HTMLSelectElement).value)"
          >
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
          <strong class="page-name">{{ currentPage.meta.pageName }}</strong>
          <span class="ver">v{{ currentPage.meta.version }}</span>
          <span class="save-tag" :class="{ dirty: isDirty }">
            {{ saving ? '保存中...' : isDirty ? '未保存' : '已同步 DB' }}
          </span>
          <span v-if="statusNotice" class="notice-txt">{{ statusNotice }}</span>
        </div>
        <div class="actions">
          <div v-if="currentPage.meta.pageKind !== 'flow'" class="dropdown-wrap" @click.stop>
            <button @click.stop="showBlockPicker = !showBlockPicker">+ 新增区块 ▾</button>
            <div v-if="showBlockPicker" class="picker-menu">
              <div
                v-for="tpl in BLOCK_TEMPLATES"
                :key="tpl.type"
                class="picker-item"
                @click="handleAddBlock(tpl.type)"
              >
                <strong>{{ tpl.label }}</strong>
                <span>{{ tpl.desc }}</span>
              </div>
            </div>
          </div>
          <button v-if="role !== 'readonly'" @click="showAiPlannerModal = true">✨ AI 建模块</button>
          <button v-if="hasHighlights" class="confirm-hl-btn" @click="clearHighlights()">✓ 确认 AI 改动</button>
          <button v-if="role !== 'readonly'" :disabled="saving" @click="saveCurrentPage()">
            保存页面
          </button>
          <button class="demo-launch-btn" @click="showDemoModal = true">▶ 演示 / Mock</button>
          <button class="codegen-launch-btn" @click="showCodegenModal = true">⚡ 生成 Vue3 代码</button>
          <div class="tools-dropdown-wrap" @click.stop>
            <button class="tools-toggle-btn" @click.stop="showToolsMenu = !showToolsMenu">工程工具 ▾</button>
            <div v-if="showToolsMenu" class="tools-menu">
              <button class="tools-item" @click="showVersionModal = true; showToolsMenu = false">🕒 版本 / Diff ({{ versions.length }})</button>
              <button class="tools-item" @click="showPermMatrixModal = true; showToolsMenu = false">🔐 权限矩阵</button>
              <button v-if="role !== 'readonly'" class="tools-item" @click="showReverseSyncModal = true; showToolsMenu = false">⇄ 反向同步</button>
              <button class="tools-item" @click="exportStandaloneHtml(currentPage); showToolsMenu = false">导出 HTML</button>
            </div>
          </div>
        </div>
      </header>

      <div class="work-split">
        <section class="canvas-col" @click="showBlockPicker = false; showToolsMenu = false">
          <div class="canvas-scroll">
            <FlowCanvas
              v-if="currentPage.meta.pageKind === 'flow'"
              :workflow="currentPage.workflow"
              :selected-id="selectedId"
              @select="selectedId = $event"
              @add-node="addFlowNode"
              @remove-node="removeFlowNode"
              :highlight-node-ids="aiHighlights.nodeIds"
              @move-node="moveFlowNode"
              @cite="citeItem"
            />
            <ScreenCanvas
              v-else-if="currentPage.meta.pageKind === 'screen'"
              :screen-view="currentPage.screenView"
              :selected-id="selectedId"
              :highlight-block-ids="aiHighlights.blockIds"
              @select="selectedId = $event"
              @cite="citeItem"
            />
            <AdminCanvas
              v-else
              :blocks="currentPage.blocks"
              :selected-id="selectedId"
              :row-height="currentPage.layout.rowHeight"
              :fields="primaryEntity?.fields || []"
              :mock-rows="currentPage.mockData[primaryEntity?.entityId || ''] || []"
              :highlight-block-ids="aiHighlights.blockIds"
              :highlight-field-keys="aiHighlights.fieldKeys"
              @select="selectedId = $event"
              @remove="removeBlock"
              @update-grid="updateBlockGrid"
              @update-size="updateBlockSize"
              @select-field="handleSelectField"
              @cite="citeItem"
            />
          </div>
          <AiChatDrawer ref="chatDrawerRef" :logs="chatLogs" :loading="aiLoading" :has-highlights="hasHighlights" @submit-prompt="handleAiPrompt" @undo="handleUndoAi" @confirm-highlights="clearHighlights" />
        </section>

        <aside class="inspector-pane">
          <div class="panel-tabs">
            <button
              v-for="t in inspectorTabs"
              :key="t.key"
              :class="{ active: activeTab === t.key }"
              @click="activeTab = t.key"
            >
              {{ t.label }}
            </button>
          </div>
          <div class="panel-body">
            <template v-if="activeTab === 'props'">
              <WorkflowConfigPanel
                v-if="currentPage.meta.pageKind === 'flow'"
                :node="activeNode"
                :workflow="currentPage.workflow"
              />
              <BlockConfigPanel
                v-else
                :block="activeBlock"
                :available-fields="primaryEntity?.fields || []"
                :all-blocks="currentPage.blocks"
                :available-hooks="scannedHooks"
              />
            </template>
            <DomainModelPanel v-else-if="activeTab === 'domain'" :entity="primaryEntity" :pages="pages" :current-page="currentPage" :blocks="currentPage.blocks" :project-dicts="projectDicts" :focused-field-key="focusedFieldKey" :focus-seq="focusSeq" :can-sync-parent="Boolean(currentPage.meta.parentPageId && role !== 'readonly')" @sync-from-parent="handleSyncFromParent" />
            <div v-else-if="activeTab === 'meta'" class="meta-stack">
              <PageMetaPanel :schema="currentPage" :pages="pages" :role="role" @sync-workflow-status="handleSyncWorkflowStatus" />
              <div class="ver-box">
                <div class="ver-head">
                  <strong>历史版本快照 ({{ versions.length }})</strong>
                  <button v-if="role !== 'readonly'" class="mini-btn" @click="handleCreateSnapshot()">
                    + 打快照
                  </button>
                </div>
                <div v-if="!versions.length" class="ver-empty">暂无快照，点击上方「保存快照」留存版本。</div>
                <div v-for="v in versions" :key="v.id" class="ver-item">
                  <div>
                    <strong>v{{ v.version }}</strong>
                    <span class="ver-note">{{ v.note || '手动快照' }}</span>
                  </div>
                  <button v-if="role !== 'readonly'" class="mini-btn" @click="handleRollback(v.id)">
                    回滚
                  </button>
                </div>
              </div>
            </div>
            <div v-else class="json-box">
              <div class="json-head">
                <span>独立页面 JSON ({{ currentPage.meta.pageId }})</span>
                <button @click="applyJsonText">应用并保存</button>
              </div>
              <textarea v-model="jsonText"></textarea>
            </div>
          </div>
        </aside>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import {
  aiModifyPdePage,
  createPageVersion,
  deletePdePage,
  listPageVersions,
  listPdePages,
  listPdeProjects,
  rollbackPageVersion,
  savePdePage,
} from '../api/pdeClient'
import { listProjectDicts, upsertProjectDict, type ProjectDictItem } from '../api/pdeDictClient'
import AdminCanvas from '../components/AdminCanvas.vue'
import AiModulePlannerModal from '../components/AiModulePlannerModal.vue'
import DemoPreviewModal from '../components/DemoPreviewModal.vue'
import CodegenPreviewModal from '../components/CodegenPreviewModal.vue'
import VersionDiffModal from '../components/VersionDiffModal.vue'
import ReverseSyncModal from '../components/ReverseSyncModal.vue'
import PermissionMatrixModal from '../components/PermissionMatrixModal.vue'
import AiChatDrawer, { type AiChatLogItem } from '../components/AiChatDrawer.vue'
import FlowCanvas from '../components/FlowCanvas.vue'
import PageMenuSidebar from '../components/PageMenuSidebar.vue'
import ScreenCanvas from '../components/ScreenCanvas.vue'
import StudioErrorBoundary from '../components/StudioErrorBoundary.vue'
import BlockConfigPanel from '../components/panels/BlockConfigPanel.vue'
import DomainModelPanel from '../components/panels/DomainModelPanel.vue'
import PageMetaPanel from '../components/panels/PageMetaPanel.vue'
import WorkflowConfigPanel from '../components/panels/WorkflowConfigPanel.vue'
import { BLOCK_TEMPLATES, createBlockFromTemplate } from '../data/blockTemplates'
import { defaultPages } from '../data/defaultPages'
import type { BlockType, PageKind, PdeBlock, PdeProjectItem, PdeSchema, PdeVersionItem } from '../types/pde'
import { exportStandaloneHtml } from '../utils/htmlExporter'
import { applyPdeOps, syncChildFieldsFromParent, type PdeHighlights } from '../utils/pdeOpsApplier'
import { buildWorkflowDictCode, deriveWorkflowStatusOptions } from '../utils/workflowStatusSync'

const props = defineProps<{ token: string; role: string; initialProjectId?: string; initialPageId?: string }>()
const emit = defineEmits<{ projectChanged: [projectId: string] }>()

type InspectorTab = 'props' | 'domain' | 'meta' | 'json'
const inspectorTabs: Array<{ key: InspectorTab; label: string }> = [
  { key: 'props', label: '组件/节点' },
  { key: 'domain', label: '字段契约' },
  { key: 'meta', label: '页面/版本' },
  { key: 'json', label: 'JSON' },
]

const projects = ref<PdeProjectItem[]>([])
const currentProjectId = ref('')
const pages = reactive<PdeSchema[]>(structuredClone(defaultPages))
const activePageId = ref<string>(pages[0].meta.pageId)
const selectedId = ref<string>(pages[0].blocks[0]?.id || '')
const activeTab = ref<InspectorTab>('props')
const focusedFieldKey = ref('')
const focusSeq = ref(0)
const handleSelectField = (fieldKey: string, blockId: string) => {
  selectedId.value = blockId
  focusedFieldKey.value = fieldKey
  focusSeq.value += 1
  activeTab.value = 'domain'
}
const leftSidebarCollapsed = ref(false)
const showBlockPicker = ref(false)
const showToolsMenu = ref(false)
const showDemoModal = ref(false)
const showCodegenModal = ref(false)
const showVersionModal = ref(false)
const showReverseSyncModal = ref(false)
const showPermMatrixModal = ref(false)
const showAiPlannerModal = ref(false)
const scannedHooks = ref<Array<{ name: string; source_file: string; signature?: string }>>([])
const handleSyncMockData = (rows: Record<string, any>[]) => {
  const eid = primaryEntity.value?.entityId || 'ent_default'
  currentPage.value.mockData = currentPage.value.mockData || {}
  currentPage.value.mockData[eid] = rows
}

const handleAiModuleCommitted = async (payload: { firstPageId?: string }) => {
  if (!currentProjectId.value) return
  await loadProjectPages(currentProjectId.value)
  if (payload?.firstPageId && pages.some((p) => p.meta.pageId === payload.firstPageId)) {
    selectPage(payload.firstPageId)
  }
  flashNotice('AI 建模块已落库，页面树与项目字典已刷新')
}
const jsonText = ref('')
const chatLogs = reactive<AiChatLogItem[]>([])
const aiLoading = ref(false)
const chatDrawerRef = ref<InstanceType<typeof AiChatDrawer> | null>(null)
const aiHighlights = reactive<PdeHighlights>({ blockIds: [], fieldKeys: [], nodeIds: [], pageIds: [] })
const hasHighlights = computed(() =>
  aiHighlights.blockIds.length > 0 ||
  aiHighlights.fieldKeys.length > 0 ||
  aiHighlights.nodeIds.length > 0 ||
  aiHighlights.pageIds.length > 0
)
const clearHighlights = (logIdx?: number) => {
  aiHighlights.blockIds = []
  aiHighlights.fieldKeys = []
  aiHighlights.nodeIds = []
  aiHighlights.pageIds = []
  if (typeof logIdx === 'number' && chatLogs[logIdx]) {
    chatLogs[logIdx].confirmed = true
  } else {
    chatLogs.forEach((l) => { if (l.role === 'ai') l.confirmed = true })
  }
}
const versions = ref<PdeVersionItem[]>([])
const projectDicts = ref<ProjectDictItem[]>([])
const saving = ref(false)
const isDirty = ref(false)
const statusNotice = ref('')
let suppressDirty = false
let autoSaveTimer: ReturnType<typeof setTimeout> | null = null

const currentPage = computed(
  () => pages.find((p) => p.meta.pageId === activePageId.value) || pages[0],
)
const primaryEntity = computed(() => currentPage.value.domainModel.entities[0])
const activeBlock = computed(() => {
  const top = [...currentPage.value.blocks, ...currentPage.value.screenView.blocks]
  const found = top.find((b) => b.id === selectedId.value)
  if (found) return found
  for (const b of currentPage.value.blocks) {
    if (b.type === 'TabGroup' && Array.isArray(b.props?.tabs)) {
      for (const tb of b.props.tabs) {
        const sub = (tb.blocks || []).find((s: PdeBlock) => s.id === selectedId.value)
        if (sub) return sub
      }
    }
  }
  return undefined
})
const activeNode = computed(() =>
  currentPage.value.workflow.nodes.find((n) => n.id === selectedId.value),
)

watch(
  currentPage,
  (val) => {
    jsonText.value = JSON.stringify(val, null, 2)
    if (!suppressDirty) {
      isDirty.value = true
      if (autoSaveTimer) clearTimeout(autoSaveTimer)
      if (currentProjectId.value && props.role !== 'readonly') {
        autoSaveTimer = setTimeout(() => {
          if (isDirty.value && !saving.value) void saveCurrentPage()
        }, 1500)
      }
    }
  },
  { deep: true, immediate: true },
)

function flashNotice(msg: string) {
  statusNotice.value = msg
  setTimeout(() => {
    if (statusNotice.value === msg) statusNotice.value = ''
  }, 2600)
}

async function loadVersions() {
  if (!currentProjectId.value || !activePageId.value) return
  try {
    versions.value = await listPageVersions(props.token, currentProjectId.value, activePageId.value)
  } catch {
    versions.value = []
  }
}

async function loadProjectPages(projectId: string) {
  currentProjectId.value = projectId
  emit('projectChanged', projectId)
  try {
    const records = await listPdePages(props.token, projectId)
    suppressDirty = true
    pages.splice(0, pages.length, ...(records.length ? records.map((r) => r.schema_json) : structuredClone(defaultPages)))
    void listProjectDicts(props.token, projectId)
      .then((list) => { projectDicts.value = list })
      .catch(() => { projectDicts.value = [] })
    const firstVisible = pages.find((p) => !p.meta.hidden) || pages[0]
    const targetPg = props.initialPageId && pages.some((p) => p.meta.pageId === props.initialPageId && !p.meta.hidden) ? props.initialPageId : firstVisible.meta.pageId
    selectPage(targetPg)
    isDirty.value = false
    setTimeout(() => {
      suppressDirty = false
    }, 0)
  } catch {
    flashNotice('后端连接失败，已回退本地示例数据')
  }
}

async function switchProject(projectId: string) {
  await loadProjectPages(projectId)
}

async function bootstrap() {
  try {
    projects.value = await listPdeProjects(props.token)
    if (!projects.value.length) return
    const target =
      projects.value.find((p) => p.id === props.initialProjectId)?.id || projects.value[0].id
    await loadProjectPages(target)
  } catch {
    flashNotice('未连接后端数据库，当前为离线示例模式')
  }
}

const selectPage = (pageId: string) => {
  suppressDirty = true
  activePageId.value = pageId
  const p = currentPage.value
  selectedId.value =
    p.meta.pageKind === 'flow'
      ? p.workflow.nodes[0]?.id || ''
      : p.meta.pageKind === 'screen'
        ? p.screenView.blocks[0]?.id || ''
        : p.blocks[0]?.id || ''
  isDirty.value = false
  setTimeout(() => {
    suppressDirty = false
  }, 0)
  void loadVersions()
}

async function saveCurrentPage(targetPage?: PdeSchema) {
  if (!currentProjectId.value || props.role === 'readonly') return
  const page = targetPage || currentPage.value
  const sortOrder = Math.max(0, pages.findIndex((p) => p.meta.pageId === page.meta.pageId) * 10)
  saving.value = true
  try {
    await savePdePage(props.token, currentProjectId.value, page, sortOrder)
    isDirty.value = false
    flashNotice('已保存到 PostgreSQL')
  } catch (err) {
    flashNotice(err instanceof Error ? `保存失败：${err.message}` : '保存失败')
  } finally {
    saving.value = false
  }
}

const duplicatePage = async (pageId: string) => {
  const src = pages.find((p) => p.meta.pageId === pageId)
  if (!src) return
  const copy = JSON.parse(JSON.stringify(src)) as PdeSchema
  const newId = `page_copy_${Date.now().toString().slice(-5)}`
  copy.meta.pageId = newId
  copy.meta.pageName = `${src.meta.pageName} (副本)`
  copy.meta.routePath = `${src.meta.routePath}_copy`
  pages.push(copy)
  selectPage(newId)
  await saveCurrentPage(copy)
  flashNotice(`已复制生成「${copy.meta.pageName}」`)
}

const handleGeneratedRelationPage = async (schema: PdeSchema) => {
  pages.push(schema)
  selectPage(schema.meta.pageId)
  await saveCurrentPage(schema)
  flashNotice(`已按表关系生成表单页「${schema.meta.pageName}」并落库`)
}

const mergePagesAsTabs = async ({ name, pageIds }: { name: string; pageIds: string[] }) => {
  const chosen = pageIds.map((id) => pages.find((p) => p.meta.pageId === id)).filter(Boolean) as PdeSchema[]
  if (chosen.length < 2) return
  const newId = `page_tabs_${Date.now().toString().slice(-5)}`
  const entId = `ent_${newId.slice(-5)}`
  const mergedFields: any[] = []
  const seenKeys = new Set<string>()
  const mergedMock: Record<string, any> = {}

  const tabs = chosen.map((p, idx) => {
    for (const f of p.domainModel.entities[0]?.fields || []) {
      if (!seenKeys.has(f.key)) {
        seenKeys.add(f.key)
        mergedFields.push(JSON.parse(JSON.stringify(f)))
      }
    }
    const firstRow = Object.values(p.mockData || {})[0]?.[0] || {}
    Object.assign(mergedMock, firstRow)
    return {
      id: `tab_${idx + 1}_${p.meta.pageId.slice(-4)}`,
      label: p.meta.pageName,
      blocks: JSON.parse(JSON.stringify(p.blocks)),
    }
  })

  const chosenIdSet = new Set(chosen.map((p) => p.meta.pageId))
  let targetParentId = chosen[0].meta.parentPageId
  while (targetParentId && chosenIdSet.has(targetParentId)) {
    const anc = pages.find((p) => p.meta.pageId === targetParentId)
    targetParentId = anc?.meta.parentPageId
  }

  const mergedPage: PdeSchema = {
    $schema: 'pde-spec-v1',
    meta: {
      projectId: chosen[0].meta.projectId,
      pageId: newId,
      parentPageId: targetParentId,
      pageName: name,
      pageKind: 'admin',
      routePath: `/tabs/${newId.slice(-5)}`,
      version: '1.0.0',
      prdSummary: `由 ${chosen.map((p) => p.meta.pageName).join('、')} 合并生成的多 Tab 页面。`,
    },
    domainModel: {
      entities: [{ entityId: entId, name, tableName: `tbl_${newId.slice(-5)}`, fields: mergedFields }],
    },
    layout: { gridCols: 12, rowHeight: 44, gap: 12 },
    blocks: [
      {
        id: `blk_tabgroup_${Date.now().toString().slice(-4)}`,
        type: 'TabGroup',
        title: name,
        grid: { x: 0, y: 0, w: 12, h: 11 },
        bindEntity: entId,
        props: { activeTabId: tabs[0].id, tabs },
      },
    ],
    workflow: { workflowId: 'wf_none', name: '未启用', nodes: [], edges: [] },
    screenView: { screenId: 'scr_none', title: '未启用', canvas: { width: 1920, height: 1080, theme: 'dark-tech' }, blocks: [] },
    mockData: { [entId]: [mergedMock] },
  }

  chosen.forEach((p) => {
    p.meta.hidden = true
    p.meta.mergedIntoPageId = newId
  })
  pages.push(mergedPage)
  selectPage(newId)
  await Promise.all([saveCurrentPage(mergedPage), ...chosen.map((p) => saveCurrentPage(p))])
  flashNotice(`已合并 ${chosen.length} 个页面为多 Tab 页「${name}」，原页面已隐藏`)
}

const removePage = async (pageId: string) => {
  const idx = pages.findIndex((p) => p.meta.pageId === pageId)
  if (idx === -1) return
  if (currentProjectId.value && props.role !== 'readonly') {
    try {
      await deletePdePage(props.token, currentProjectId.value, pageId)
    } catch {
      /* ignore */
    }
  }
  pages.splice(idx, 1)
  const restored = pages.filter((p) => p.meta.mergedIntoPageId === pageId)
  for (const r of restored) {
    delete r.meta.hidden
    delete r.meta.mergedIntoPageId
    void saveCurrentPage(r)
  }
  if (activePageId.value === pageId) {
    const nextVisible = pages.find((p) => !p.meta.hidden) || pages[0]
    if (nextVisible) selectPage(nextVisible.meta.pageId)
  }
}

const createPage = async ({
  name,
  kind,
  parentPageId,
}: {
  name: string
  kind: PageKind
  parentPageId?: string
}) => {
  const pageId = `page_${Date.now().toString().slice(-5)}`
  const parent = parentPageId ? pages.find((p) => p.meta.pageId === parentPageId) : undefined
  const newPage: PdeSchema = structuredClone(
    defaultPages.find((d) => d.meta.pageKind === kind) || defaultPages[0],
  )
  newPage.meta.pageId = pageId
  newPage.meta.parentPageId = parentPageId
  newPage.meta.pageName = name
  newPage.meta.pageKind = kind
  newPage.meta.routePath = parent
    ? `${parent.meta.routePath}/${pageId.slice(-4)}`
    : `/page/${pageId.slice(-4)}`
  newPage.meta.version = '1.0.0'
  if (parent) {
    newPage.domainModel = JSON.parse(JSON.stringify(parent.domainModel))
    newPage.mockData = JSON.parse(JSON.stringify(parent.mockData || {}))
    const synced = syncChildFieldsFromParent(parent, newPage)
    Object.assign(newPage, synced.nextPage)
  } else {
    // 新建独立主入口页面：拥有自己独立的领域实体 ID，不再混用其他主页面的字段
    const entId = `ent_${pageId.slice(-5)}`
    if (newPage.domainModel.entities[0]) {
      newPage.domainModel.entities[0].entityId = entId
      newPage.domainModel.entities[0].name = name
    }
  }
  pages.push(newPage)
  selectPage(pageId)
  await saveCurrentPage(newPage)
}

const citeItem = (item: { id: string; title: string }) => {
  selectedId.value = item.id
  chatDrawerRef.value?.insertCitation({
    id: item.id,
    title: item.title,
    snippet: JSON.parse(JSON.stringify(item)),
  })
}

const handleAiPrompt = async ({ text, focusedSnippets }: { text: string; focusedSnippets: unknown[] }) => {
  if (!currentProjectId.value) {
    chatLogs.push({ role: 'error', text: '当前未连接到后端项目，无法调用 AI 接口' })
    return
  }
  if (props.role === 'readonly') {
    chatLogs.push({ role: 'error', text: '只读角色不允许发起 AI 修改' })
    return
  }
  chatLogs.push({ role: 'user', text })
  aiLoading.value = true
  try {
    const resp = await aiModifyPdePage(props.token, currentProjectId.value, activePageId.value, {
      prompt: text,
      selected_id: selectedId.value,
      focused_snippets: focusedSnippets,
      schema: currentPage.value,
    })
    if (resp.mode === 'query' || !resp.ops.length) {
      chatLogs.push({ role: 'ai', text: resp.summary, source: resp.source })
      return
    }
    const syncParentOps = resp.ops.filter((o) => o.op === 'sync_from_parent')
    const subpageOps = resp.ops.filter((o) => o.op === 'create_subpage')
    const pageOps = resp.ops.filter((o) => o.op !== 'create_subpage' && o.op !== 'sync_from_parent')
    const allChanges: string[] = []
    let snapshotVersionId: string | undefined

    if (pageOps.length) {
      const { nextPage, changes, highlights } = applyPdeOps(currentPage.value, pageOps, selectedId.value)
      aiHighlights.blockIds = highlights.blockIds
      aiHighlights.fieldKeys = highlights.fieldKeys
      aiHighlights.nodeIds = highlights.nodeIds
      allChanges.push(...changes)
      try {
        await saveCurrentPage(currentPage.value)
        const snap = await createPageVersion(props.token, currentProjectId.value, activePageId.value, {
          version: currentPage.value.meta.version,
          note: `AI 修改前自动快照: ${text.slice(0, 24)}`,
        })
        snapshotVersionId = snap.id
      } catch {
        /* 快照失败不阻断应用 */
      }
      const idx = pages.findIndex((p) => p.meta.pageId === activePageId.value)
      if (idx !== -1) {
        suppressDirty = true
        pages[idx] = nextPage
        setTimeout(() => {
          suppressDirty = false
        }, 0)
        await saveCurrentPage(nextPage)
        await loadVersions()
      }
    }

    if (syncParentOps.length) {
      const syncRes = await handleSyncFromParent(true)
      if (syncRes) allChanges.push(...syncRes.changes)
    }

    const parentIdForSub = activePageId.value
    for (const sub of subpageOps) {
      const subName = String(sub.pageName || '新建子页面')
      const subKind = (['admin', 'form', 'flow', 'screen'].includes(sub.pageKind) ? sub.pageKind : 'form') as PageKind
      await createPage({ name: subName, kind: subKind, parentPageId: parentIdForSub })
      aiHighlights.pageIds = [...aiHighlights.pageIds, activePageId.value]
      allChanges.push(`+ 新增子页面: 「${subName}」(${subKind})，已挂载至左侧页面树并落库`)
    }

    chatLogs.push({
      role: 'ai',
      text: resp.summary,
      source: resp.source,
      changes: allChanges,
      ops: resp.ops,
      snapshotVersionId,
    })
  } catch (err) {
    chatLogs.push({
      role: 'error',
      text: err instanceof Error ? err.message : String(err),
    })
  } finally {
    aiLoading.value = false
  }
}

async function handleUndoAi(logIndex: number, versionId: string) {
  if (!currentProjectId.value) return
  try {
    const restored = await rollbackPageVersion(
      props.token,
      currentProjectId.value,
      activePageId.value,
      versionId,
    )
    const idx = pages.findIndex((p) => p.meta.pageId === activePageId.value)
    if (idx !== -1) {
      suppressDirty = true
      pages[idx] = restored.schema_json
      isDirty.value = false
      setTimeout(() => {
        suppressDirty = false
      }, 0)
    }
    if (chatLogs[logIndex]) chatLogs[logIndex].undone = true
    clearHighlights()
    await loadVersions()
    flashNotice('已撤销 AI 修改并恢复快照')
  } catch (err) {
    flashNotice(err instanceof Error ? `撤销失败：${err.message}` : '撤销失败')
  }
}

const updateBlockSize = (id: string, size: { w: number; h: number }) => {
  const list =
    currentPage.value.meta.pageKind === 'screen'
      ? currentPage.value.screenView.blocks
      : currentPage.value.blocks
  const target = list.find((b) => b.id === id)
  if (target) {
    target.grid.w = size.w
    target.grid.h = size.h
  }
}

const updateBlockGrid = (id: string, pos: { x: number; y: number }) => {
  const list =
    currentPage.value.meta.pageKind === 'screen'
      ? currentPage.value.screenView.blocks
      : currentPage.value.blocks
  const target = list.find((b) => b.id === id)
  if (target) {
    target.grid.x = pos.x
    target.grid.y = pos.y
  }
}

const removeBlock = (id: string) => {
  const before = currentPage.value.blocks.length
  currentPage.value.blocks = currentPage.value.blocks.filter((b) => b.id !== id)
  if (currentPage.value.blocks.length === before) {
    for (const b of currentPage.value.blocks) {
      if (b.type === 'TabGroup' && Array.isArray(b.props?.tabs)) {
        for (const tb of b.props.tabs) {
          if (Array.isArray(tb.blocks)) tb.blocks = tb.blocks.filter((s: PdeBlock) => s.id !== id)
        }
      }
    }
  }
}

const handleAddBlock = (type: BlockType) => {
  const list =
    currentPage.value.meta.pageKind === 'screen'
      ? currentPage.value.screenView.blocks
      : currentPage.value.blocks
  const maxY = list.reduce((m, b) => Math.max(m, b.grid.y + b.grid.h), 0)
  const blk = createBlockFromTemplate(type, maxY, primaryEntity.value?.entityId || 'ent_default')
  list.push(blk)
  selectedId.value = blk.id
  showBlockPicker.value = false
}

const addFlowNode = (type: 'condition' | 'approval' | 'end' = 'approval') => {
  const id = `wf_node_${Date.now().toString().slice(-4)}`
  const titleMap = { condition: '新增条件分支', approval: '新增会签节点', end: '流程结束' }
  const cfgMap = { condition: { expression: 'total_amount > 100000' }, approval: { role: 'finance' }, end: {} }
  const maxX = currentPage.value.workflow.nodes.reduce((m, n) => Math.max(m, n.position.x), 0)
  currentPage.value.workflow.nodes.push({
    id,
    type,
    title: titleMap[type],
    position: { x: Math.min(maxX + 160, 720), y: 260 },
    config: cfgMap[type],
  })
  selectedId.value = id
}

const removeFlowNode = (id: string) => {
  currentPage.value.workflow.nodes = currentPage.value.workflow.nodes.filter((n) => n.id !== id)
  currentPage.value.workflow.edges = currentPage.value.workflow.edges.filter((e) => e.source !== id && e.target !== id)
  if (selectedId.value === id) selectedId.value = currentPage.value.workflow.nodes[0]?.id || ''
}

const moveFlowNode = (id: string, pos: { x: number; y: number }) => {
  const node = currentPage.value.workflow.nodes.find((n) => n.id === id)
  if (node) node.position = pos
}

async function handleSyncFromParent(silent = false) {
  const parentId = currentPage.value.meta.parentPageId
  if (!parentId) {
    if (!silent) flashNotice('当前页面没有关联父页面')
    return null
  }
  const parent = pages.find((p) => p.meta.pageId === parentId)
  if (!parent) {
    if (!silent) flashNotice('未找到对应的父页面')
    return null
  }
  const res = syncChildFieldsFromParent(parent, currentPage.value)
  const idx = pages.findIndex((p) => p.meta.pageId === activePageId.value)
  if (idx !== -1) {
    suppressDirty = true
    pages[idx] = res.nextPage
    setTimeout(() => { suppressDirty = false }, 0)
    aiHighlights.blockIds = res.highlights.blockIds
    aiHighlights.fieldKeys = res.highlights.fieldKeys
    await saveCurrentPage(res.nextPage)
    if (!silent) {
      flashNotice(res.addedKeys.length ? `已同步新增 ${res.addedKeys.length} 个字段` : '字段已与父页表格一致')
    }
  }
  return res
}

async function handleSyncWorkflowStatus() {
  const boundId = currentPage.value.meta.boundWorkflowPageId
  if (!boundId) {
    flashNotice('请先在页面配置中绑定审批流')
    return
  }
  const flowPage = pages.find((p) => p.meta.pageId === boundId && p.meta.pageKind === 'flow')
  if (!flowPage) {
    flashNotice('未找到绑定的审批流页面')
    return
  }
  if (!currentProjectId.value || props.role === 'readonly') return
  const dictCode = buildWorkflowDictCode(currentPage.value.meta.pageId)
  const prevDict = projectDicts.value.find((d) => d.dict_code === dictCode)
  const options = deriveWorkflowStatusOptions(flowPage.workflow, prevDict?.options)
  try {
    await upsertProjectDict(props.token, currentProjectId.value, dictCode, {
      dict_name: `${currentPage.value.meta.pageName}状态字典`,
      description: `007a: 由审批流「${flowPage.meta.pageName}」一键推导的状态枚举`,
      options,
    })
    projectDicts.value = await listProjectDicts(props.token, currentProjectId.value)
    // 当前页 status 字段（若存在）自动指向该状态字典
    let bound = false
    for (const ent of currentPage.value.domainModel.entities) {
      for (const f of ent.fields) {
        if (f.key === 'status') {
          f.dictCode = dictCode
          bound = true
        }
      }
    }
    if (bound) await saveCurrentPage()
    flashNotice(`已推导状态字典 ${dictCode}（${options.length} 项）${bound ? '，status 字段已绑定' : ''}`)
  } catch (err) {
    flashNotice(err instanceof Error ? `状态字典推导失败：${err.message}` : '状态字典推导失败')
  }
}

const applyJsonText = async () => {
  try {
    const parsed = JSON.parse(jsonText.value)
    const idx = pages.findIndex((p) => p.meta.pageId === activePageId.value)
    if (idx !== -1) {
      pages[idx] = parsed
      activePageId.value = parsed.meta.pageId
      await saveCurrentPage(parsed)
    }
  } catch {
    alert('JSON 格式有误，请检查语法')
  }
}

async function handleApplyPatchedSchema(nextSchema: PdeSchema) {
  const idx = pages.findIndex((p) => p.meta.pageId === activePageId.value)
  if (idx !== -1) {
    pages[idx] = nextSchema
    await saveCurrentPage(nextSchema)
    showVersionModal.value = false
    flashNotice('已按选中变更动态更新当前页面')
  }
}

const handleHooksLoaded = (hs: Array<{ name: string; source_file: string; signature?: string }>) => {
  scannedHooks.value = hs
}

async function handleApplyLocalSchema(nextSchema: PdeSchema) {
  if (!currentProjectId.value || props.role === 'readonly') return
  // 红线：合入前必须先落「反向同步前自动备份」快照；备份失败则中止合入，绝不直接覆盖当前页
  await saveCurrentPage()
  try {
    await createPageVersion(props.token, currentProjectId.value, activePageId.value, {
      note: '反向同步前自动备份',
    })
  } catch (err) {
    flashNotice(err instanceof Error ? `备份快照失败，已中止合入：${err.message}` : '备份快照失败，已中止合入')
    return
  }
  const idx = pages.findIndex((p) => p.meta.pageId === activePageId.value)
  if (idx !== -1) {
    suppressDirty = true
    pages[idx] = nextSchema
    setTimeout(() => {
      suppressDirty = false
    }, 0)
    await saveCurrentPage(nextSchema)
    await loadVersions()
  }
  showReverseSyncModal.value = false
  flashNotice('已按本地 Schema 合入选中变更，合入前已自动备份快照')
}

function bumpPatchVersion(ver: string): string {
  const parts = ver.split('.').map((n) => parseInt(n, 10) || 0)
  while (parts.length < 3) parts.push(0)
  parts[2] += 1
  return parts.slice(0, 3).join('.')
}

async function handleCreateSnapshot(customNote?: string) {
  if (!currentProjectId.value || props.role === 'readonly') return
  await saveCurrentPage()
  const note = (typeof customNote === 'string' ? customNote.trim() : '') || prompt('请输入快照备注（可选）：', `v${currentPage.value.meta.version} 快照`)
  if (note === null) return
  const nextVersion = bumpPatchVersion(currentPage.value.meta.version)
  try {
    await createPageVersion(props.token, currentProjectId.value, activePageId.value, {
      version: nextVersion,
      note,
    })
    currentPage.value.meta.version = nextVersion
    await loadVersions()
    flashNotice(`已创建版本快照 v${nextVersion}`)
  } catch (err) {
    flashNotice(err instanceof Error ? `快照失败：${err.message}` : '快照失败')
  }
}

async function handleRollback(versionId: string) {
  if (!currentProjectId.value || props.role === 'readonly') return
  if (!confirm('确认将当前页面回滚到该历史快照？')) return
  try {
    const restored = await rollbackPageVersion(
      props.token,
      currentProjectId.value,
      activePageId.value,
      versionId,
    )
    const idx = pages.findIndex((p) => p.meta.pageId === activePageId.value)
    if (idx !== -1) {
      suppressDirty = true
      pages[idx] = restored.schema_json
      isDirty.value = false
      setTimeout(() => {
        suppressDirty = false
      }, 0)
    }
    flashNotice('已回滚至所选版本')
  } catch (err) {
    flashNotice(err instanceof Error ? `回滚失败：${err.message}` : '回滚失败')
  }
}

watch(
  () => props.initialProjectId,
  (nextId) => {
    if (nextId && nextId !== currentProjectId.value) void loadProjectPages(nextId)
  },
)

onMounted(bootstrap)
</script>

<style scoped>
.pde-studio {
  display: flex;
  height: calc(100vh - 86px);
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 12px;
  overflow: hidden;
}
.main-area { flex: 1; display: flex; flex-direction: column; overflow: hidden; min-width: 0; }
.studio-topbar { position: relative; display: flex; justify-content: space-between; align-items: center; padding: 8px 14px; background: #fff; border-bottom: 1px solid #e2e8f0; gap: 10px; flex-wrap: wrap; min-height: 48px; }
.left-info { display: flex; align-items: center; gap: 8px; flex: 1; min-width: 0; overflow: hidden; white-space: nowrap; }
.sidebar-toggle-btn { padding: 4px 8px; border: 1px solid #cbd5e1; background: #f8fafc; border-radius: 6px; cursor: pointer; font-size: 12px; flex-shrink: 0; white-space: nowrap; }
.sidebar-toggle-btn:hover { background: #eff6ff; border-color: #93c5fd; }
.proj-sel { padding: 4px 8px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12px; background: #f8fafc; flex-shrink: 0; max-width: 150px; }
.page-name { font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ver { padding: 2px 6px; background: #dbeafe; color: #1d4ed8; border-radius: 4px; font-size: 11px; flex-shrink: 0; }
.save-tag { padding: 2px 7px; border-radius: 999px; font-size: 11px; background: #dcfce7; color: #15803d; flex-shrink: 0; }
.save-tag.dirty { background: #fef3c7; color: #b45309; }
.notice-txt { position: fixed; top: 14px; left: 50%; transform: translateX(-50%); z-index: 2000; background: #0f172a; color: #f8fafc; padding: 5px 14px; border-radius: 999px; font-size: 12px; box-shadow: 0 6px 18px rgba(15, 23, 42, 0.25); pointer-events: none; max-width: 480px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.actions { display: flex; align-items: center; gap: 6px; flex-shrink: 0; white-space: nowrap; }
.actions button { padding: 6px 10px; border: 1px solid #cbd5e1; background: #fff; border-radius: 6px; cursor: pointer; font-size: 12px; }
.actions button.demo-launch-btn { background: #10b981; color: #052e16; border-color: #059669; font-weight: 600; }
.actions button.codegen-launch-btn { background: #0f172a; color: #38bdf8; border-color: #0284c7; font-weight: 600; }
.actions button.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.actions button.confirm-hl-btn { background: #fef3c7; color: #b45309; border-color: #f59e0b; font-weight: 600; }
.dropdown-wrap { position: relative; display: inline-block; }
.picker-menu { position: absolute; right: 0; top: 34px; width: 250px; background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; box-shadow: 0 8px 20px rgba(0, 0, 0, 0.12); z-index: 40; padding: 6px; }
.picker-item { padding: 8px; border-radius: 6px; cursor: pointer; display: flex; flex-direction: column; gap: 2px; }
.picker-item:hover { background: #eff6ff; }
.picker-item strong { font-size: 12px; color: #0f172a; }
.picker-item span { font-size: 11px; color: #64748b; }
.tools-dropdown-wrap { position: relative; display: inline-block; }
.tools-menu { position: absolute; right: 0; top: 34px; width: 200px; background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; box-shadow: 0 8px 20px rgba(0, 0, 0, 0.12); z-index: 40; padding: 6px; display: flex; flex-direction: column; gap: 2px; }
.tools-menu button { text-align: left; padding: 8px 10px; border: none; background: transparent; border-radius: 6px; cursor: pointer; font-size: 12px; white-space: nowrap; }
.tools-menu button:hover { background: #eff6ff; }
.work-split { display: flex; flex: 1; overflow: hidden; min-height: 0; }
.canvas-col { flex: 1; display: flex; flex-direction: column; overflow: hidden; min-width: 0; }
.canvas-scroll { flex: 1; padding: 14px; overflow: auto; background: #f8fafc; }
.inspector-pane { width: 390px; border-left: 1px solid #e2e8f0; display: flex; flex-direction: column; background: #f8fafc; flex-shrink: 0; }
.panel-tabs { display: grid; grid-template-columns: repeat(4, 1fr); background: #fff; border-bottom: 1px solid #e2e8f0; }
.panel-tabs button { padding: 9px 4px; border: none; background: transparent; font-size: 12px; cursor: pointer; color: #64748b; border-bottom: 2px solid transparent; }
.panel-tabs button.active { color: #2563eb; font-weight: 600; border-bottom-color: #2563eb; background: #eff6ff; }
.panel-body { flex: 1; padding: 12px; overflow: auto; display: flex; flex-direction: column; }
.meta-stack { display: flex; flex-direction: column; gap: 12px; }
.ver-box { background: #fff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px; display: flex; flex-direction: column; gap: 8px; }
.ver-head { display: flex; justify-content: space-between; align-items: center; font-size: 12px; }
.ver-empty { font-size: 12px; color: #64748b; }
.ver-item { display: flex; justify-content: space-between; align-items: center; padding: 6px 8px; background: #f8fafc; border-radius: 6px; font-size: 12px; gap: 8px; }
.ver-note { margin-left: 6px; color: #64748b; font-size: 11px; }
.mini-btn { padding: 3px 8px; border: 1px solid #cbd5e1; border-radius: 4px; background: #fff; cursor: pointer; font-size: 11px; }
.json-box { flex: 1; display: flex; flex-direction: column; }
.json-head { display: flex; justify-content: space-between; align-items: center; font-size: 12px; margin-bottom: 6px; }
.json-head button { padding: 3px 8px; background: #2563eb; color: #fff; border: none; border-radius: 4px; cursor: pointer; }
textarea { flex: 1; width: 100%; font-family: monospace; font-size: 12px; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px; }
</style>
