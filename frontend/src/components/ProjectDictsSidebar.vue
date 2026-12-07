<template>
  <div class="dict-panel">
    <div class="ds-toolbar">
      <span>项目字典（{{ dicts.length }}）</span>
      <button v-if="writable" class="ds-primary" @click.stop="openCreate">+ 新建字典</button>
    </div>
    <div class="ds-list">
      <div v-for="d in dicts" :key="d.dict_code" class="ds-item">
        <div class="ds-row" @click.stop="expanded = expanded === d.dict_code ? '' : d.dict_code">
          <span class="chev">{{ expanded === d.dict_code ? '▾' : '▸' }}</span>
          <strong class="code">{{ d.dict_code }}</strong>
          <span class="tag">{{ d.dict_name }}</span>
          <span class="cnt">{{ d.options.length }}项</span>
          <template v-if="writable">
            <button class="edit" @click.stop="openEdit(d)">编辑</button>
            <button class="del" title="删除字典" @click.stop="removeDict(d)">✕</button>
          </template>
        </div>
        <div v-if="expanded === d.dict_code" class="ds-opts">
          <div v-if="d.description" class="ds-desc">{{ d.description }}</div>
          <div v-for="opt in d.options" :key="opt.value" class="ds-opt">
            <span class="dot" :class="`c-${opt.color}`" /><span class="mono">{{ opt.value }}</span><span class="lbl">{{ opt.label }}</span>
          </div>
          <div v-if="!d.options.length" class="ds-empty">暂无选项</div>
        </div>
      </div>
      <div v-if="!dicts.length" class="ds-empty">暂无字典，点击上方「+ 新建字典」创建。</div>
    </div>
    <div v-if="toast" class="ds-toast">{{ toast }}</div>
    <div v-if="showModal" class="modal-mask" @click.self="showModal = false">
      <div class="modal-box">
        <h4>{{ editing ? '编辑字典' : '新建字典' }}</h4>
        <label>字典编码：<input v-model="form.dict_code" :disabled="editing" placeholder="如：order_status" /></label>
        <label>字典名称：<input v-model="form.dict_name" placeholder="如：订单状态" /></label>
        <label>描述：<input v-model="form.description" placeholder="用途说明（可选）" /></label>
        <div class="opt-head"><span>选项（{{ form.options.length }}）</span><button class="sub" @click="addOption">+ 加选项</button></div>
        <div class="opt-list">
          <div v-for="(opt, i) in form.options" :key="i" class="opt-line">
            <input v-model="opt.value" placeholder="值" /><input v-model="opt.label" placeholder="展示名" />
            <select v-model="opt.color"><option v-for="c in COLORS" :key="c" :value="c">{{ c }}</option></select>
            <button class="del" title="移除选项" @click="form.options.splice(i, 1)">✕</button>
          </div>
          <div v-if="!form.options.length" class="ds-empty">暂无选项，点击「+ 加选项」添加。</div>
        </div>
        <div class="modal-actions"><button @click="showModal = false">取消</button><button class="primary" @click="confirmSave">保存</button></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { deleteProjectDict, listProjectDicts, upsertProjectDict } from '../api/pdeDictClient';
import type { DictOptionColor, ProjectDictItem, ProjectDictOption } from '../api/pdeDictClient';

defineOptions({ name: 'ProjectDictsSidebar' });
const props = defineProps<{ token: string; projectId: string; role: string }>();
const emit = defineEmits<{ (e: 'dicts-updated', dicts: ProjectDictItem[]): void }>();
const writable = computed(() => props.role !== 'readonly');
const COLORS: DictOptionColor[] = ['blue', 'green', 'amber', 'red', 'gray'];
const dicts = ref<ProjectDictItem[]>([]);
const expanded = ref('');
const toast = ref('');
const showModal = ref(false);
const editing = ref(false);
const form = ref<{ dict_code: string; dict_name: string; description: string; options: ProjectDictOption[] }>({
  dict_code: '', dict_name: '', description: '', options: [],
});

const flash = (msg: string) => { toast.value = msg; setTimeout(() => { if (toast.value === msg) toast.value = ''; }, 2200); };

async function load() {
  if (!props.projectId) return;
  try {
    dicts.value = await listProjectDicts(props.token, props.projectId);
    emit('dicts-updated', dicts.value);
  } catch (err) { flash(err instanceof Error ? err.message : '加载字典失败'); }
}

const openCreate = () => {
  editing.value = false;
  form.value = { dict_code: '', dict_name: '', description: '', options: [] };
  showModal.value = true;
};

const openEdit = (d: ProjectDictItem) => {
  editing.value = true;
  form.value = { dict_code: d.dict_code, dict_name: d.dict_name, description: d.description, options: d.options.map((o) => ({ ...o })) };
  showModal.value = true;
};

const addOption = () => { form.value.options.push({ value: '', label: '', color: 'blue' }); };

async function confirmSave() {
  const f = form.value;
  if (!f.dict_code.trim() || !f.dict_name.trim()) { flash('请填写字典编码与名称'); return; }
  if (f.options.some((o) => !o.value.trim())) { flash('选项值不能为空'); return; }
  try {
    await upsertProjectDict(props.token, props.projectId, f.dict_code.trim(), {
      dict_name: f.dict_name.trim(), description: f.description.trim(), options: f.options,
    });
    showModal.value = false;
    flash(editing.value ? '字典已更新' : '字典已创建');
    await load();
  } catch (err) { flash(err instanceof Error ? err.message : '保存失败'); }
}

async function removeDict(d: ProjectDictItem) {
  if (!window.confirm(`确认删除字典「${d.dict_code}」？`)) return;
  try {
    await deleteProjectDict(props.token, props.projectId, d.dict_code);
    if (expanded.value === d.dict_code) expanded.value = '';
    flash('字典已删除');
    await load();
  } catch (err) { flash(err instanceof Error ? err.message : '删除失败'); }
}

watch(() => props.projectId, () => void load());
onMounted(() => void load());
</script>

<style scoped>
.dict-panel { flex: 1; min-height: 0; display: flex; flex-direction: column; overflow: hidden; font-size: 12px; }
.ds-toolbar { display: flex; justify-content: space-between; align-items: center; padding: 8px 10px 6px; font-weight: 600; }
.ds-primary { padding: 4px 8px; background: #2563eb; color: #fff; border: none; border-radius: 4px; cursor: pointer; font-size: 11px; }
.ds-list { flex: 1; overflow: auto; padding: 0 8px; display: flex; flex-direction: column; gap: 6px; }
.ds-item { border: 1px solid #1e293b; border-radius: 6px; background: #1e293b; overflow: hidden; }
.ds-row { display: flex; align-items: center; gap: 6px; padding: 7px 8px; cursor: pointer; }
.ds-row:hover { background: #26334d; }
.chev { color: #38bdf8; flex-shrink: 0; } .cnt { margin-left: 4px; color: #94a3b8; font-size: 10px; flex-shrink: 0; }
.code { color: #fbbf24; font-family: monospace; }
.tag { font-size: 10px; padding: 1px 5px; border-radius: 3px; background: #334155; color: #bae6fd; flex-shrink: 0; }
.edit { margin-left: auto; padding: 2px 6px; background: #172554; color: #38bdf8; border: 1px solid #38bdf8; border-radius: 4px; cursor: pointer; font-size: 10px; flex-shrink: 0; }
.edit:hover { background: #1d4ed8; color: #fff; }
.del { border: none; background: transparent; color: #94a3b8; cursor: pointer; flex-shrink: 0; } .del:hover { color: #f87171; }
.ds-opts { border-top: 1px solid #334155; padding: 6px 8px; display: flex; flex-direction: column; gap: 4px; max-height: 180px; overflow: auto; }
.ds-desc { color: #94a3b8; font-size: 11px; }
.ds-opt { display: flex; align-items: center; gap: 6px; font-size: 11px; }
.dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.c-blue { background: #3b82f6; } .c-green { background: #22c55e; } .c-amber { background: #f59e0b; } .c-red { background: #ef4444; } .c-gray { background: #94a3b8; }
.mono { color: #fbbf24; font-family: monospace; } .lbl { color: #cbd5e1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ds-empty { padding: 12px 8px; color: #64748b; text-align: center; }
.ds-toast { position: fixed; left: 250px; bottom: 20px; z-index: 80; background: #0f172a; color: #38bdf8; border: 1px solid #38bdf8; padding: 6px 12px; border-radius: 6px; font-size: 12px; }
.modal-mask { position: fixed; inset: 0; background: rgba(15, 23, 42, 0.6); display: flex; align-items: center; justify-content: center; z-index: 50; }
.modal-box { width: 420px; background: #fff; color: #0f172a; padding: 16px; border-radius: 8px; display: flex; flex-direction: column; gap: 10px; font-size: 13px; }
.modal-box label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; }
.modal-box input, .modal-box select { padding: 6px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 12px; }
.opt-head { display: flex; justify-content: space-between; align-items: center; font-weight: 600; }
.sub { padding: 3px 7px; background: #1e293b; color: #bae6fd; border: 1px solid #334155; border-radius: 4px; cursor: pointer; font-size: 11px; }
.opt-list { display: flex; flex-direction: column; gap: 6px; max-height: 200px; overflow: auto; border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px; background: #f8fafc; }
.opt-line { display: flex; align-items: center; gap: 4px; }
.opt-line input { flex: 1; min-width: 0; } .opt-line select { width: 70px; flex-shrink: 0; } .opt-line .del { width: 24px; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; }
.modal-actions button { padding: 5px 12px; border: 1px solid #cbd5e1; border-radius: 4px; cursor: pointer; }
.modal-actions button.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
</style>
