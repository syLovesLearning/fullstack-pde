<script setup lang="ts">
import { onMounted, ref } from 'vue'
import {
  createPdeProject,
  deletePdeProject,
  listPdeProjects,
  updatePdeProject,
} from '../api/pdeClient'
import type { PdeProjectItem } from '../types/pde'

const props = defineProps<{ token: string; role: string; activeProjectId: string }>()
const emit = defineEmits<{ openProject: [projectId: string] }>()

const projects = ref<PdeProjectItem[]>([])
const loading = ref(false)
const errMsg = ref('')
const showCreate = ref(false)
const newName = ref('')
const newDesc = ref('')
const seedPages = ref(true)
const editingId = ref('')
const editName = ref('')
const editDesc = ref('')

async function loadProjects() {
  loading.value = true
  errMsg.value = ''
  try {
    projects.value = await listPdeProjects(props.token)
  } catch (err) {
    errMsg.value = err instanceof Error ? err.message : '加载项目失败'
  } finally {
    loading.value = false
  }
}

async function handleCreate() {
  if (!newName.value.trim()) return
  try {
    const created = await createPdeProject(props.token, {
      name: newName.value.trim(),
      description: newDesc.value.trim(),
      seed_default_pages: seedPages.value,
    })
    showCreate.value = false
    newName.value = ''
    newDesc.value = ''
    await loadProjects()
    emit('openProject', created.id)
  } catch (err) {
    errMsg.value = err instanceof Error ? err.message : '创建失败'
  }
}

function startEdit(p: PdeProjectItem) {
  editingId.value = p.id
  editName.value = p.name
  editDesc.value = p.description || ''
}

async function saveEdit(projectId: string) {
  if (!editName.value.trim()) return
  try {
    await updatePdeProject(props.token, projectId, { name: editName.value.trim(), description: editDesc.value.trim() })
    editingId.value = ''
    await loadProjects()
  } catch (err) {
    errMsg.value = err instanceof Error ? err.message : '更新失败'
  }
}

async function handleDelete(projectId: string) {
  if (!confirm('确认删除该项目及其全部页面与版本快照？')) return
  try {
    await deletePdeProject(props.token, projectId)
    await loadProjects()
  } catch (err) {
    errMsg.value = err instanceof Error ? err.message : '删除失败'
  }
}

onMounted(loadProjects)
</script>

<template>
  <div class="proj-wrap">
    <div class="proj-head">
      <div>
        <h2>PDE 项目管理</h2>
        <p class="sub">所有项目、页面契约（JSONB）与历史快照均持久化在 PostgreSQL 中。</p>
      </div>
      <div class="head-actions">
        <button class="btn" @click="loadProjects">刷新</button>
        <button v-if="role !== 'readonly'" class="btn btn-primary" @click="showCreate = true">+ 新建项目</button>
      </div>
    </div>

    <div v-if="errMsg" class="err-box">{{ errMsg }}</div>
    <div v-if="loading" class="empty">加载中...</div>

    <div v-else class="proj-grid">
      <div
        v-for="p in projects"
        :key="p.id"
        class="proj-card"
        :class="{ active: p.id === activeProjectId }"
      >
        <template v-if="editingId === p.id">
          <input v-model="editName" class="inp" placeholder="项目名称" />
          <textarea v-model="editDesc" class="inp" rows="2" placeholder="项目说明"></textarea>
          <div class="card-foot">
            <button class="btn" @click="editingId = ''">取消</button>
            <button class="btn btn-primary" @click="saveEdit(p.id)">保存</button>
          </div>
        </template>
        <template v-else>
          <div class="card-top">
            <strong>{{ p.name }}</strong>
            <span class="badge badge-blue">{{ p.page_count ?? 0 }} 个页面</span>
          </div>
          <div class="code-line">{{ p.project_code }}</div>
          <p class="desc">{{ p.description || '暂无描述' }}</p>
          <div class="card-foot">
            <button class="btn btn-primary" @click="$emit('openProject', p.id)">进入工作台</button>
            <div v-if="role !== 'readonly'" class="mini-ops">
              <button class="btn" @click="startEdit(p)">编辑</button>
              <button v-if="projects.length > 1" class="btn danger" @click="handleDelete(p.id)">删除</button>
            </div>
          </div>
        </template>
      </div>
    </div>

    <div v-if="showCreate" class="modal-mask" @click.self="showCreate = false">
      <div class="modal-box">
        <h3>新建 PDE 项目</h3>
        <input v-model="newName" class="inp" placeholder="项目名称（如：订单中心原型套件）" />
        <textarea v-model="newDesc" class="inp" rows="3" placeholder="项目简介（可选）"></textarea>
        <label class="chk">
          <input v-model="seedPages" type="checkbox" />
          <span>初始化默认 4 类示例页面（列表/表单/流程/大屏）</span>
        </label>
        <div class="card-foot">
          <button class="btn" @click="showCreate = false">取消</button>
          <button class="btn btn-primary" @click="handleCreate">创建并进入</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.proj-wrap { display: flex; flex-direction: column; gap: 16px; }
.proj-head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
.proj-head h2 { margin: 0; font-size: 18px; }
.sub { margin: 4px 0 0; font-size: 13px; color: var(--muted); }
.head-actions { display: flex; gap: 8px; }
.err-box { background: var(--err-soft); color: var(--err); padding: 10px 14px; border-radius: 8px; font-size: 13px; }
.empty { color: var(--muted); font-size: 13px; padding: 20px; text-align: center; }
.proj-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }
.proj-card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; display: flex; flex-direction: column; gap: 10px; }
.proj-card.active { border-color: var(--primary); box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.12); }
.card-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.code-line { font-family: monospace; font-size: 11px; color: var(--muted); }
.desc { margin: 0; font-size: 13px; color: #475569; min-height: 36px; line-height: 1.5; }
.card-foot { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-top: auto; }
.mini-ops { display: flex; gap: 6px; }
.danger { color: var(--err); border-color: #fecaca; }
.inp { width: 100%; padding: 8px 10px; border: 1px solid var(--border); border-radius: 8px; font-size: 13px; }
.chk { display: flex; align-items: center; gap: 8px; font-size: 12px; color: #334155; }
.modal-mask { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.35); display: flex; align-items: center; justify-content: center; z-index: 100; }
.modal-box { width: 380px; max-width: 92vw; background: var(--card); border-radius: 12px; padding: 20px; display: flex; flex-direction: column; gap: 12px; }
.modal-box h3 { margin: 0; font-size: 16px; }
</style>
