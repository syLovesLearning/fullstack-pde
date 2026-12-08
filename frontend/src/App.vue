<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import {
  devLogin,
  fetchAuthMode,
  fetchMe,
  loginUser,
  registerUser,
  type UserInfo,
} from './api/client'
import ApiTester from './components/ApiTester.vue'
import PasscodeGate from './components/PasscodeGate.vue'
import PdeProjectManager from './components/PdeProjectManager.vue'
import PdeStudioView from './views/PdeStudioView.vue'
import SqlFieldImportView from './views/SqlFieldImportView.vue'
import VisionImportView from './views/VisionImportView.vue'

interface StaticMenuItem {
  menu_key: 'studio' | 'vision_import' | 'sql_import' | 'projects' | 'api'
  title: string
  group_name: string
  icon: string
}

const STATIC_MENUS: StaticMenuItem[] = [
  { menu_key: 'studio', title: 'PDE 原型工作台', group_name: '工作台', icon: '❖' },
  { menu_key: 'vision_import', title: '识图建页', group_name: '工作台', icon: '📷' },
  { menu_key: 'sql_import', title: 'SQL 字段录入', group_name: '工作台', icon: '🗄️' },
  { menu_key: 'projects', title: '项目管理', group_name: '工作台', icon: '◈' },
  { menu_key: 'api', title: '接口测试台', group_name: '系统管理', icon: '⌘' },
]

const ROLE_OPTIONS = [
  { code: 'admin', label: '管理员 (admin)' },
  { code: 'user', label: '研发成员 (user)' },
  { code: 'readonly', label: '只读访客 (readonly)' },
]

const activeTab = ref<'studio' | 'vision_import' | 'sql_import' | 'projects' | 'api'>('studio')
const activeProjectId = ref('')
const activeJumpPageId = ref('')
const token = ref('')
const currentUser = ref<UserInfo | null>(null)
const collapsedGroups = ref<Record<string, boolean>>({})
const sidebarCollapsed = ref(false)
const initError = ref('')
const isDevMode = ref(true)
const showAuthModal = ref(false)
const authMode = ref<'login' | 'register'>('login')
const formUser = ref('')
const formPwd = ref('')
const authErr = ref('')
const formRole = ref<'user' | 'readonly'>('user')
const formGroups = ref('public,engineering')

const groupedMenus = computed(() => {
  const map: Record<string, StaticMenuItem[]> = {}
  for (const item of STATIC_MENUS) {
    ;(map[item.group_name] ||= []).push(item)
  }
  return map
})

const currentMenuTitle = computed(
  () => STATIC_MENUS.find((m) => m.menu_key === activeTab.value)?.title || 'PDE 原型工作台',
)

async function applyAuth(auth: { access_token: string; user: UserInfo }) {
  token.value = auth.access_token
  currentUser.value = auth.user
  localStorage.setItem('pde_token', auth.access_token)
}

function logout() {
  localStorage.removeItem('pde_token')
  token.value = ''
  currentUser.value = null
}

async function switchDevRole(roleCode: string) {
  initError.value = ''
  const uname = roleCode === 'admin' ? 'shenyang' : `preview_${roleCode}`
  const groups =
    roleCode === 'admin'
      ? ['public', 'engineering', 'product']
      : roleCode === 'user'
        ? ['public', 'engineering']
        : ['public']
  try {
    await applyAuth(await devLogin(uname, roleCode, groups))
  } catch (err) {
    initError.value = err instanceof Error ? err.message : '切换角色失败'
  }
}

async function submitAuthForm() {
  authErr.value = ''
  try {
    if (authMode.value === 'login') {
      await applyAuth(await loginUser(formUser.value.trim(), formPwd.value))
    } else {
      await applyAuth(
        await registerUser(
          formUser.value.trim(),
          formPwd.value,
          formRole.value,
          formGroups.value
            .split(',')
            .map((s) => s.trim())
            .filter(Boolean),
        ),
      )
    }
    showAuthModal.value = false
    formPwd.value = ''
  } catch (err) {
    authErr.value = err instanceof Error ? err.message : String(err)
  }
}

function openProjectInStudio(projectId: string) {
  activeProjectId.value = projectId
  activeJumpPageId.value = ''
  activeTab.value = 'studio'
}

function openPageInStudio(payload: { projectId: string; pageId: string }) {
  activeProjectId.value = payload.projectId
  activeJumpPageId.value = payload.pageId
  activeTab.value = 'studio'
}

onMounted(async () => {
  try {
    isDevMode.value = !(await fetchAuthMode()).require_passcode
  } catch {
    isDevMode.value = true
  }
  const saved = localStorage.getItem('pde_token') || localStorage.getItem('agent_token')
  if (saved) {
    try {
      await applyAuth({ access_token: saved, user: await fetchMe(saved) })
      return
    } catch {
      localStorage.removeItem('pde_token')
    }
  }
  if (isDevMode.value) await switchDevRole('admin')
})
</script>

<template>
  <PasscodeGate v-if="!token" @authenticated="applyAuth" />
  <div v-else class="admin-layout">
    <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <div class="logo-box">
        <span class="logo-dot"></span>
        <strong>PDE 原型工作台</strong>
        <button
          class="sidebar-collapse-btn"
          title="收起/展开导航"
          @click="sidebarCollapsed = !sidebarCollapsed"
        >
          {{ sidebarCollapsed ? '▶' : '◀' }}
        </button>
      </div>
      <div class="menu-scroll">
        <div v-for="(list, grp) in groupedMenus" :key="grp" class="menu-group">
          <div class="grp-title" @click="collapsedGroups[grp] = !collapsedGroups[grp]">
            <span>{{ grp }}</span>
            <span>{{ collapsedGroups[grp] ? '+' : '−' }}</span>
          </div>
          <template v-if="!collapsedGroups[grp]">
            <button
              v-for="m in list"
              :key="m.menu_key"
              class="nav-item"
              :class="{ active: activeTab === m.menu_key }"
              :title="m.title"
              @click="activeTab = m.menu_key"
            >
              <span class="nav-icon">{{ m.icon }}</span>
              <span class="nav-text">{{ m.title }}</span>
            </button>
          </template>
        </div>
      </div>
      <div class="sidebar-foot" @click="activeTab = 'projects'">
        ◈ Fullstack PDE · /pde/
      </div>
    </aside>

    <div class="main-area">
      <header class="topbar">
        <div class="crumb">
          <strong>{{ currentMenuTitle }}</strong>
          <template v-if="currentUser">
            <span class="badge badge-ok">{{ currentUser.username }} · {{ currentUser.role }}</span>
            <span class="badge badge-blue">组: {{ currentUser.groups.join(',') }}</span>
          </template>
        </div>
        <div class="auth-actions">
          <label v-if="isDevMode" class="dev-switch">
            <span>预览角色</span>
            <select
              class="m-input"
              :value="currentUser?.role || 'admin'"
              @change="switchDevRole(($event.target as HTMLSelectElement).value)"
            >
              <option v-for="r in ROLE_OPTIONS" :key="r.code" :value="r.code">{{ r.label }}</option>
            </select>
          </label>
          <button v-if="!currentUser" class="btn btn-primary" @click="showAuthModal = true">
            登录/注册
          </button>
          <template v-if="currentUser">
            <button class="btn" @click="showAuthModal = true">切换账号</button>
            <button class="btn" @click="logout">退出</button>
          </template>
        </div>
      </header>

      <main class="content-body" :class="{ 'content-studio': activeTab === 'studio' }">
        <div v-if="initError" class="err-banner">{{ initError }}</div>
        <template v-else>
          <PdeStudioView
            v-if="activeTab === 'studio'"
            :token="token"
            :role="currentUser?.role || 'user'"
            :initial-project-id="activeProjectId"
            :initial-page-id="activeJumpPageId"
            @project-changed="(id) => (activeProjectId = id)"
          />
          <PdeProjectManager
            v-else-if="activeTab === 'projects'"
            :token="token"
            :role="currentUser?.role || 'user'"
            :active-project-id="activeProjectId"
            @open-project="openProjectInStudio"
          />
          <ApiTester v-else-if="activeTab === 'api'" :token="token" />
          <VisionImportView
            v-show="activeTab === 'vision_import'"
            :token="token"
            :role="currentUser?.role || 'user'"
            :active-project-id="activeProjectId"
            @open-studio="openPageInStudio"
          />
          <SqlFieldImportView
            v-show="activeTab === 'sql_import'"
            :token="token"
            :role="currentUser?.role || 'user'"
            :active-project-id="activeProjectId"
            @open-studio="openPageInStudio"
          />
        </template>
      </main>
    </div>

    <div v-if="showAuthModal" class="modal-mask" @click.self="showAuthModal = false">
      <div class="modal">
        <h3>{{ authMode === 'login' ? '账号密码登录' : '注册新账号' }}</h3>
        <input v-model="formUser" class="m-input" placeholder="用户名" />
        <input v-model="formPwd" type="password" class="m-input" placeholder="密码" />
        <template v-if="authMode === 'register'">
          <select v-model="formRole" class="m-input">
            <option value="user">user</option>
            <option value="readonly">readonly</option>
          </select>
          <input v-model="formGroups" class="m-input" placeholder="分组如 public,engineering" />
        </template>
        <p v-if="authErr" class="err-txt">{{ authErr }}</p>
        <div class="m-actions">
          <button class="btn" @click="authMode = authMode === 'login' ? 'register' : 'login'">
            {{ authMode === 'login' ? '去注册' : '去登录' }}
          </button>
          <button class="btn btn-primary" @click="submitAuthForm">确认</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.admin-layout { display: flex; min-height: 100vh; background: #f1f5f9; }
.sidebar { width: 230px; background: #0f172a; color: #e2e8f0; display: flex; flex-direction: column; flex-shrink: 0; transition: width 0.2s ease; }
.sidebar.collapsed { width: 64px; }
.sidebar.collapsed .logo-box { padding: 16px 8px; }
.sidebar.collapsed .logo-box strong { display: none; }
.sidebar.collapsed .grp-title { display: none; }
.sidebar.collapsed .nav-text { display: none; }
.sidebar.collapsed .nav-item { justify-content: center; padding: 9px 4px; }
.sidebar.collapsed .sidebar-foot { font-size: 10px; overflow: hidden; white-space: nowrap; }
.sidebar-collapse-btn { margin-left: auto; width: 22px; height: 22px; flex-shrink: 0; display: inline-flex; align-items: center; justify-content: center; padding: 0; border: 1px solid #334155; border-radius: 6px; background: #1e293b; color: #94a3b8; font-size: 10px; cursor: pointer; }
.sidebar-collapse-btn:hover { background: #2563eb; border-color: #2563eb; color: #fff; }
.logo-box { padding: 16px 18px; font-size: 15px; border-bottom: 1px solid #1e293b; display: flex; align-items: center; gap: 8px; }
.logo-dot { width: 10px; height: 10px; border-radius: 50%; background: #38bdf8; }
.menu-scroll { flex: 1; padding: 10px; overflow-y: auto; }
.menu-group { margin-bottom: 12px; }
.grp-title { font-size: 11px; color: #64748b; padding: 6px 10px; display: flex; justify-content: space-between; cursor: pointer; text-transform: uppercase; }
.nav-item { width: 100%; text-align: left; padding: 9px 12px; border: none; border-radius: 8px; background: transparent; color: #cbd5e1; font-size: 13px; display: flex; align-items: center; gap: 8px; cursor: pointer; margin-bottom: 2px; }
.nav-item:hover { background: #1e293b; color: #fff; }
.nav-item.active { background: #2563eb; color: #fff; font-weight: 600; }
.sidebar-foot { padding: 12px 16px; border-top: 1px solid #1e293b; font-size: 12px; color: #94a3b8; cursor: pointer; }
.main-area { flex: 1; display: flex; flex-direction: column; min-width: 0; }
.topbar { background: var(--card); border-bottom: 1px solid var(--border); padding: 12px 24px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
.crumb, .auth-actions, .dev-switch { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12px; }
.content-body { padding: 20px 24px; max-width: 1320px; width: 100%; margin: 0 auto; flex: 1; }
.content-body.content-studio { padding: 12px 16px; max-width: none; display: flex; flex-direction: column; min-height: 0; }
.err-banner { background: var(--err-soft); color: var(--err); padding: 12px 16px; border-radius: 8px; }
.err-txt { color: var(--err); font-size: 12px; margin: 0; }
.modal-mask { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.35); display: flex; align-items: center; justify-content: center; z-index: 100; }
.modal { background: var(--card); padding: 20px; border-radius: 12px; width: 320px; display: flex; flex-direction: column; gap: 10px; }
.m-input { padding: 6px 10px; border: 1px solid var(--border); border-radius: 8px; font-size: 13px; }
.m-actions { display: flex; justify-content: space-between; }
</style>
