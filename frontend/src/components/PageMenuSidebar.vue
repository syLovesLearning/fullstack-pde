<template>
  <aside class="page-sidebar" @click="closeMenus">
    <div class="side-header">
      <div class="side-tabs">
        <button :class="{ active: sideTab === 'pages' }" @click.stop="sideTab = 'pages'">页面树</button>
        <button :class="{ active: sideTab === 'models' }" @click.stop="sideTab = 'models'">表与关系</button>
        <button :class="{ active: sideTab === 'dicts' }" @click.stop="sideTab = 'dicts'">项目字典</button>
      </div>
      <template v-if="sideTab === 'pages'">
        <div class="hdr-top">
          <span>页面树 ({{ visiblePages.length }})</span>
          <button class="new-btn" @click.stop="openCreateModal()">+ 新建</button>
        </div>
        <div class="hdr-btns">
          <button class="sub-btn" title="将多个页面合并为一个多Tab页面" @click.stop="openMergeModal">合并Tab</button>
          <button class="sub-btn" title="给当前选中页面新增子页面" @click.stop="openCreateModal(activePageId)">+ 子页</button>
        </div>
      </template>
    </div>

    <div v-if="sideTab === 'pages'" class="menu-list">
      <div v-for="node in treeItems" :key="node.page.meta.pageId" :style="{ paddingLeft: `${node.depth * 14 + 8}px` }">
        <div
          class="menu-item"
          :class="{ active: node.page.meta.pageId === activePageId, 'ai-changed': highlightPageIds?.includes(node.page.meta.pageId) }"
          @click="$emit('select', node.page.meta.pageId)"
          @contextmenu.prevent.stop="openContextMenu($event, node.page.meta.pageId)"
        >
          <div class="item-top">
            <span class="page-title" :title="node.page.meta.pageName">{{ node.depth > 0 ? '↳ ' : '' }}{{ node.page.meta.pageName }}</span>
            <div class="top-right">
              <span class="kind-tag">{{ kindLabel(node.page.meta.pageKind) }}</span>
              <button v-if="visiblePages.length > 1" class="del-icon" title="删除页面" @click.stop="$emit('remove', node.page.meta.pageId)">✕</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <SqlModelsSidebar
      v-else-if="sideTab === 'models' && projectId"
      :token="token || ''"
      :project-id="projectId"
      :role="role || 'user'"
      class="models-fill"
      @generated-page="$emit('generated-page', $event)"
    />
    <div v-else-if="sideTab === 'models'" class="models-hint">请先选择项目后再维护表与关系</div>
    <ProjectDictsSidebar
      v-else-if="sideTab === 'dicts' && projectId"
      :token="token || ''"
      :project-id="projectId"
      :role="role || 'user'"
      class="models-fill"
      @dicts-updated="$emit('dicts-updated', $event)"
    />
    <div v-else-if="sideTab === 'dicts'" class="models-hint">请先选择项目后再维护项目字典</div>

    <div v-if="ctxMenu.visible" class="ctx-menu" :style="{ left: `${ctxMenu.x}px`, top: `${ctxMenu.y}px` }" @click.stop>
      <div class="ctx-item" @click="copyPageIdFromCtx(ctxMenu.targetPageId)">📋 复制 pageId</div>
      <div class="ctx-item" @click="duplicateFromCtx(ctxMenu.targetPageId)">❐ 复制此页面</div>
      <div class="ctx-item" @click="openCreateModal(ctxMenu.targetPageId)">+ 新增子页面</div>
      <div v-if="visiblePages.length > 1" class="ctx-item danger" @click="removeFromCtx(ctxMenu.targetPageId)">删除此页面</div>
    </div>
    <div v-if="copyToast" class="copy-toast">{{ copyToast }}</div>

    <div v-if="showModal" class="modal-mask" @click.self="showModal = false">
      <div class="modal-box">
        <h4>{{ parentForNew ? '新增子页面（继承父级字段模型）' : '新建页面（独立 JSON 契约）' }}</h4>
        <label>页面名称：<input v-model="newName" placeholder="如：报价明细子页" /></label>
        <label>页面类型：
          <select v-model="newKind">
            <option value="admin">中后台列表/工作台</option>
            <option value="form">表单录入页</option>
            <option value="flow">审批流程页</option>
            <option value="screen">数据大屏页</option>
          </select>
        </label>
        <div class="modal-actions">
          <button @click="showModal = false">取消</button>
          <button class="primary" @click="confirmCreate">创建</button>
        </div>
      </div>
    </div>


    <div v-if="showMergeModal" class="modal-mask" @click.self="showMergeModal = false">
      <div class="modal-box">
        <h4>合并多个页面为多 Tab 页</h4>
        <label>新页面名称：<input v-model="mergeName" placeholder="如：招标应标确认（合并Tab）" /></label>
        <div class="merge-list">
          <label
            v-for="node in treeItems"
            :key="node.page.meta.pageId"
            class="merge-chk"
            :style="{ paddingLeft: `${node.depth * 16 + 4}px` }"
          >
            <input type="checkbox" :value="node.page.meta.pageId" v-model="mergeSelectedIds" />
            <span>{{ node.depth > 0 ? '↳ ' : '' }}{{ node.page.meta.pageName }}</span>
          </label>
        </div>
        <div class="modal-actions">
          <button @click="showMergeModal = false">取消</button>
          <button class="primary" :disabled="mergeSelectedIds.length < 2" @click="confirmMerge">
            合并 ({{ mergeSelectedIds.length }} 个Tab)
          </button>
        </div>
      </div>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue';
import type { PageKind, PdeSchema } from '../types/pde';
import type { ProjectDictItem } from '../api/pdeDictClient';
import SqlModelsSidebar from './SqlModelsSidebar.vue';
import ProjectDictsSidebar from './ProjectDictsSidebar.vue';

const props = defineProps<{ pages: PdeSchema[]; activePageId: string; highlightPageIds?: string[]; token?: string; projectId?: string; role?: string }>();
const sideTab = ref<'pages' | 'models' | 'dicts'>('pages');
const emit = defineEmits<{
  (e: 'select', pageId: string): void;
  (e: 'remove', pageId: string): void;
  (e: 'create', payload: { name: string; kind: PageKind; parentPageId?: string }): void;
  (e: 'duplicate', pageId: string): void;
  (e: 'merge-tabs', payload: { name: string; pageIds: string[] }): void;
  (e: 'generated-page', schema: PdeSchema): void;
  (e: 'dicts-updated', dicts: ProjectDictItem[]): void;
}>();

const showModal = ref(false);
const newName = ref('');
const newKind = ref<PageKind>('form');
const parentForNew = ref<string | undefined>(undefined);
const ctxMenu = reactive({ visible: false, x: 0, y: 0, targetPageId: '' });
const showMergeModal = ref(false);
const mergeName = ref('合并多Tab工作台');
const mergeSelectedIds = ref<string[]>([]);

const openMergeModal = () => {
  mergeName.value = '合并多Tab页面';
  mergeSelectedIds.value = treeItems.value.slice(0, Math.min(4, treeItems.value.length)).map((n) => n.page.meta.pageId);
  showMergeModal.value = true;
};
const confirmMerge = () => {
  if (mergeSelectedIds.value.length < 2) return;
  emit('merge-tabs', { name: mergeName.value.trim() || '合并多Tab页面', pageIds: [...mergeSelectedIds.value] });
  showMergeModal.value = false;
};
const copyToast = ref('');
const copyPageIdFromCtx = async (pageId: string) => {
  ctxMenu.visible = false;
  try {
    await navigator.clipboard.writeText(pageId);
  } catch {
    const ta = document.createElement('textarea');
    ta.value = pageId;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    document.body.removeChild(ta);
  }
  copyToast.value = `已复制 pageId: ${pageId}`;
  setTimeout(() => { if (copyToast.value.includes(pageId)) copyToast.value = ''; }, 2200);
};
const duplicateFromCtx = (pageId: string) => { ctxMenu.visible = false; emit('duplicate', pageId); };
const kindLabel = (k: PageKind) => ({ admin: '后台', form: '表单', flow: '流程', screen: '大屏' }[k]);

const visiblePages = computed(() => props.pages.filter((p) => !p.meta.hidden));

const treeItems = computed(() => {
  const list: Array<{ page: PdeSchema; depth: number }> = [];
  const visible = visiblePages.value;
  const visibleIds = new Set(visible.map((p) => p.meta.pageId));
  const roots = visible.filter((p) => !p.meta.parentPageId || !visibleIds.has(p.meta.parentPageId));
  const childrenMap = new Map<string, PdeSchema[]>();
  visible.forEach((p) => {
    if (p.meta.parentPageId && visibleIds.has(p.meta.parentPageId)) {
      const arr = childrenMap.get(p.meta.parentPageId) || [];
      arr.push(p);
      childrenMap.set(p.meta.parentPageId, arr);
    }
  });
  const walk = (p: PdeSchema, depth: number) => {
    list.push({ page: p, depth });
    (childrenMap.get(p.meta.pageId) || []).forEach((c) => walk(c, depth + 1));
  };
  roots.forEach((r) => walk(r, 0));
  visible.forEach((p) => { if (!list.some((i) => i.page.meta.pageId === p.meta.pageId)) list.push({ page: p, depth: 0 }); });
  return list;
});

const openContextMenu = (e: MouseEvent, pageId: string) => {
  ctxMenu.visible = true;
  ctxMenu.x = Math.min(e.clientX, window.innerWidth - 160);
  ctxMenu.y = Math.min(e.clientY, window.innerHeight - 90);
  ctxMenu.targetPageId = pageId;
};
const closeMenus = () => { ctxMenu.visible = false; };
const openCreateModal = (parentId?: string) => {
  ctxMenu.visible = false;
  parentForNew.value = parentId;
  newKind.value = parentId ? 'form' : 'admin';
  showModal.value = true;
};
const removeFromCtx = (pageId: string) => { ctxMenu.visible = false; emit('remove', pageId); };
const confirmCreate = () => {
  emit('create', { name: newName.value.trim() || (parentForNew.value ? '新建子页面' : '新建页面'), kind: newKind.value, parentPageId: parentForNew.value });
  newName.value = '';
  showModal.value = false;
};
</script>

<style scoped>
.page-sidebar { width: 230px; background: #0f172a; color: #e2e8f0; display: flex; flex-direction: column; border-right: 1px solid #1e293b; position: relative; }
.side-header { display: flex; flex-direction: column; gap: 8px; padding: 10px 12px; font-size: 13px; font-weight: 600; border-bottom: 1px solid #1e293b; }
.side-tabs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
.side-tabs button { padding: 5px 4px; border: 1px solid #334155; background: #0f172a; color: #94a3b8; border-radius: 4px; cursor: pointer; font-size: 11px; }
.side-tabs button.active { background: #172554; color: #38bdf8; border-color: #38bdf8; }
.models-fill { flex: 1; min-height: 0; display: flex; flex-direction: column; overflow: hidden; }
.models-hint { flex: 1; display: flex; align-items: center; justify-content: center; color: #64748b; font-size: 12px; text-align: center; padding: 12px; }
.hdr-top { display: flex; justify-content: space-between; align-items: center; }
.top-right { display: flex; align-items: center; gap: 4px; flex-shrink: 0; }
.page-title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.hdr-btns { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
.img-btn { padding: 4px 7px; background: #0f172a; color: #fde68a; border: 1px solid #f59e0b; border-radius: 4px; cursor: pointer; font-size: 11px; }
.img-modal { width: 420px; }
.img-preview-wrap { max-height: 180px; overflow: auto; border: 1px solid #cbd5e1; border-radius: 6px; padding: 4px; background: #f8fafc; }
.img-preview-wrap img { width: 100%; display: block; border-radius: 4px; }
.paste-tip { padding: 24px 12px; border: 1px dashed #94a3b8; border-radius: 6px; text-align: center; color: #64748b; font-size: 12px; background: #f8fafc; }
.chk-line { display: flex; align-items: center; gap: 6px; font-size: 12px; }
.chk-line input { width: auto; }
.sub-btn { padding: 4px 7px; background: #1e293b; color: #bae6fd; border: 1px solid #334155; border-radius: 4px; cursor: pointer; font-size: 11px; }
.sub-btn:hover { background: #334155; }
.new-btn { padding: 4px 8px; background: #2563eb; color: #fff; border: none; border-radius: 4px; cursor: pointer; font-size: 11px; }
.item-ops { display: flex; align-items: center; gap: 4px; }
.add-sub-icon { border: 1px solid #334155; background: #0f172a; color: #38bdf8; border-radius: 3px; cursor: pointer; font-size: 10px; padding: 0 4px; }
.add-sub-icon:hover { background: #1e293b; }
.menu-list { flex: 1; overflow: auto; padding: 8px; display: flex; flex-direction: column; gap: 6px; }
.menu-item { padding: 8px 10px; border-radius: 6px; background: #1e293b; cursor: pointer; border: 1px solid transparent; }
.menu-item.active { border-color: #38bdf8; background: #172554; }
.menu-item.ai-changed { border-color: #f59e0b; box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.35); }
.item-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; font-size: 12px; font-weight: 500; }
.kind-tag { font-size: 10px; padding: 1px 5px; border-radius: 3px; background: #334155; color: #bae6fd; flex-shrink: 0; }
.item-sub { display: flex; justify-content: space-between; align-items: center; margin-top: 5px; font-size: 11px; color: #94a3b8; }
.del-icon { border: none; background: transparent; color: #94a3b8; cursor: pointer; font-size: 11px; }
.ctx-menu { position: fixed; z-index: 60; width: 145px; background: #fff; color: #0f172a; border: 1px solid #cbd5e1; border-radius: 6px; box-shadow: 0 8px 20px rgba(0,0,0,.18); padding: 4px; font-size: 12px; }
.ctx-item { padding: 7px 10px; border-radius: 4px; cursor: pointer; }
.ctx-item:hover { background: #eff6ff; color: #1d4ed8; }
.ctx-item.danger:hover { background: #fee2e2; color: #dc2626; }
.copy-toast { position: fixed; left: 20px; bottom: 20px; z-index: 80; background: #0f172a; color: #38bdf8; border: 1px solid #38bdf8; padding: 6px 12px; border-radius: 6px; font-size: 12px; box-shadow: 0 6px 16px rgba(0,0,0,.25); }
.modal-mask { position: fixed; inset: 0; background: rgba(15,23,42,.6); display: flex; align-items: center; justify-content: center; z-index: 50; }
.modal-box { width: 320px; background: #fff; color: #0f172a; padding: 16px; border-radius: 8px; display: flex; flex-direction: column; gap: 10px; font-size: 13px; }
.modal-box input, .modal-box select { width: 100%; padding: 6px; margin-top: 4px; border: 1px solid #cbd5e1; border-radius: 4px; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 6px; }
.modal-actions button { padding: 5px 12px; border: 1px solid #cbd5e1; border-radius: 4px; cursor: pointer; }
.modal-actions button.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.merge-list { display: flex; flex-direction: column; gap: 6px; max-height: 200px; overflow-y: auto; border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px; background: #f8fafc; }
.merge-chk { display: flex; align-items: center; gap: 6px; font-size: 12px; cursor: pointer; }
.merge-chk input { width: auto; margin: 0; }
</style>
