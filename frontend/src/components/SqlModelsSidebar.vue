<template>
  <div class="sql-models">
    <div class="sm-toolbar">
      <span>表与关系（{{ tables.length }}/{{ relations.length }}）</span>
      <button v-if="writable" class="sm-primary" @click.stop="showDdl = true">+ 导入多表 DDL</button>
    </div>
    <div class="sm-list">
      <div v-for="t in tables" :key="t.table_name" class="sm-item">
        <div class="sm-row" @click.stop="expanded = expanded === t.table_name ? '' : t.table_name">
          <span class="chev">{{ expanded === t.table_name ? '▾' : '▸' }}</span>
          <strong class="tname">{{ t.table_name }}</strong>
          <span class="tag">{{ t.table_title || '未命名' }}</span>
          <button v-if="writable" class="gen" title="按表关系一键生成表单页" @click.stop="generatePage(t)">⚡ 生成表单</button>
          <span class="cnt">{{ t.columns.length }}字段</span>
        </div>
        <div v-if="expanded === t.table_name" class="sm-cols">
          <div v-for="c in t.columns" :key="c.key" class="sm-col">
            <span class="mono">{{ c.key }}</span><span class="dim">{{ c.sql_type }}</span>
            <span v-if="c.is_pk" class="pk">PK</span><span class="lbl">{{ c.label }}</span>
          </div>
        </div>
      </div>
      <div v-if="!tables.length" class="sm-empty">暂无表结构，点击上方「导入多表 DDL」批量导入。</div>
    </div>
    <div class="sm-rel">
      <div class="sm-rel-head">
        <span>表关系（{{ relations.length }}）</span>
        <button v-if="writable && tables.length > 1" class="sub" @click.stop="openRelForm">+ 添加表关系</button>
      </div>
      <div v-for="r in relations" :key="r.id" class="sm-rel-item">
        <span class="rel-txt">{{ r.source_table }}.{{ r.source_field }} → {{ r.target_table }}.{{ r.target_field }}</span>
        <span class="tag">{{ r.relation_type }}</span>
        <button v-if="writable" class="del" title="删除关系" @click.stop="removeRelation(r.id)">✕</button>
      </div>
      <div v-if="!relations.length" class="sm-empty">暂无关系，可添加 1:N / N:1 / 1:1 关联。</div>
    </div>
    <div v-if="toast" class="sm-toast">{{ toast }}</div>
    <div v-if="showDdl" class="modal-mask" @click.self="showDdl = false">
      <div class="modal-box wide">
        <h4>批量导入多表 DDL</h4>
        <textarea v-model="ddlText" class="ddl-input" placeholder="粘贴多段 CREATE TABLE 语句（支持 REFERENCES 与 *_id 列名自动推荐候选关系）..." />
        <div class="modal-actions"><button @click="showDdl = false">取消</button><button class="primary" @click="importDdl">解析并导入</button></div>
      </div>
    </div>
    <div v-if="showRel" class="modal-mask" @click.self="showRel = false">
      <div class="modal-box">
        <h4>添加表关系</h4>
        <label>关系类型：<select v-model="relForm.relation_type"><option value="N:1">N:1（多对一）</option><option value="1:N">1:N（一对多）</option><option value="1:1">1:1（一对一）</option></select></label>
        <label>源表：<select v-model="relForm.source_table"><option v-for="t in tables" :key="t.table_name" :value="t.table_name">{{ t.table_name }}</option></select></label>
        <label>源字段：<select v-model="relForm.source_field"><option v-for="k in colKeys(relForm.source_table)" :key="k" :value="k">{{ k }}</option></select></label>
        <label>目标表：<select v-model="relForm.target_table"><option v-for="t in tables" :key="t.table_name" :value="t.table_name">{{ t.table_name }}</option></select></label>
        <label>目标字段：<select v-model="relForm.target_field"><option v-for="k in colKeys(relForm.target_table)" :key="k" :value="k">{{ k }}</option></select></label>
        <label>展示字段（可选）：<select v-model="relForm.display_field"><option value="">（无）</option><option v-for="k in colKeys(relForm.target_table)" :key="k" :value="k">{{ k }}</option></select></label>
        <div class="modal-actions"><button @click="showRel = false">取消</button><button class="primary" @click="confirmRel">保存关系</button></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { apiRequest } from '../api/client';
import type { PdeSchema } from '../types/pde';
import { buildSchemaFromTableRelations } from '../utils/relationFormGenerator';
import { parseMultiSqlDdl, type SqlRelationDef, type SqlTableDef } from '../utils/sqlDdlParser';

const props = defineProps<{ token: string; projectId: string; role: string }>();
const emit = defineEmits<{ (e: 'generated-page', schema: PdeSchema): void }>();
const writable = computed(() => props.role !== 'readonly');
const tables = ref<SqlTableDef[]>([]);
const relations = ref<SqlRelationDef[]>([]);
const expanded = ref('');
const toast = ref('');
const showDdl = ref(false);
const ddlText = ref('');
const showRel = ref(false);
const relForm = ref({ source_table: '', relation_type: 'N:1', target_table: '', source_field: 'id', target_field: 'id', display_field: '' });

// 非 UUID 占位项目 ID（如 proj_pde_demo）请求 /models 会产生 HTTP 422 噪音，先本地守卫
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

const flash = (msg: string) => { toast.value = msg; setTimeout(() => { if (toast.value === msg) toast.value = ''; }, 2200); };
const colKeys = (name: string) => tables.value.find((t) => t.table_name === name)?.columns.map((c) => c.key) || [];

async function load() {
  if (!UUID_RE.test(props.projectId || '')) { tables.value = []; relations.value = []; return; }
  try {
    const data = await apiRequest<{ tables: SqlTableDef[]; relations: SqlRelationDef[] }>(
      `/api/v1/pde/projects/${props.projectId}/models`, { token: props.token },
    );
    tables.value = data.tables || [];
    relations.value = data.relations || [];
  } catch (err) { flash(err instanceof Error ? err.message : '加载表库失败'); }
}

async function save() {
  if (!UUID_RE.test(props.projectId || '')) return;
  try {
    await apiRequest(`/api/v1/pde/projects/${props.projectId}/models`, { method: 'PUT', token: props.token, body: { tables: tables.value, relations: relations.value } });
    flash('表库已保存');
  } catch (err) { flash(err instanceof Error ? err.message : '保存失败'); }
}

function importDdl() {
  const { tables: parsedTables, suggestedRelations } = parseMultiSqlDdl(ddlText.value);
  if (!parsedTables.length) { flash('未解析到 CREATE TABLE，请检查 DDL'); return; }
  const merged = new Map(tables.value.map((t) => [t.table_name, t]));
  parsedTables.forEach((t) => merged.set(t.table_name, t));
  tables.value = [...merged.values()];
  const sig = (r: SqlRelationDef) => `${r.source_table}.${r.source_field}->${r.target_table}.${r.target_field}`;
  const exist = new Set(relations.value.map(sig));
  const fresh = suggestedRelations.filter((r) => !exist.has(sig(r)));
  relations.value = [...relations.value, ...fresh];
  showDdl.value = false;
  ddlText.value = '';
  void save();
  flash(`已导入 ${parsedTables.length} 张表${fresh.length ? `，推荐 ${fresh.length} 条关系` : ''}`);
}

const openRelForm = () => {
  relForm.value = { source_table: tables.value[0]?.table_name || '', relation_type: 'N:1', target_table: tables.value[1]?.table_name || tables.value[0]?.table_name || '', source_field: 'id', target_field: 'id', display_field: '' };
  showRel.value = true;
};

function confirmRel() {
  const f = relForm.value;
  if (!f.source_table || !f.target_table || f.source_table === f.target_table || !f.source_field || !f.target_field) { flash('请选择源/目标表与字段，且源目标表不能相同'); return; }
  relations.value.push({ id: `rel_${Date.now().toString().slice(-6)}_${relations.value.length + 1}`, source_table: f.source_table, target_table: f.target_table, relation_type: f.relation_type as SqlRelationDef['relation_type'], source_field: f.source_field, target_field: f.target_field, display_field: f.display_field });
  showRel.value = false;
  void save();
}

const removeRelation = (id: string) => { relations.value = relations.value.filter((r) => r.id !== id); void save(); };
const generatePage = (t: SqlTableDef) => {
  emit('generated-page', buildSchemaFromTableRelations(t, tables.value, relations.value, props.projectId));
  flash(`已按表关系生成「${t.table_title || t.table_name}表单」`);
};
watch(() => props.projectId, () => void load());
onMounted(() => void load());
</script>

<style scoped>
.sql-models { flex: 1; min-height: 0; display: flex; flex-direction: column; overflow: hidden; font-size: 12px; }
.sm-toolbar { display: flex; justify-content: space-between; align-items: center; padding: 8px 10px 6px; font-weight: 600; }
.sm-primary { padding: 4px 8px; background: #2563eb; color: #fff; border: none; border-radius: 4px; cursor: pointer; font-size: 11px; }
.sm-list { flex: 1; overflow: auto; padding: 0 8px; display: flex; flex-direction: column; gap: 6px; }
.sm-item { border: 1px solid #1e293b; border-radius: 6px; background: #1e293b; overflow: hidden; }
.sm-row { display: flex; align-items: center; gap: 6px; padding: 7px 8px; cursor: pointer; }
.sm-row:hover { background: #26334d; }
.chev { color: #38bdf8; flex-shrink: 0; } .cnt { margin-left: 4px; color: #94a3b8; font-size: 10px; flex-shrink: 0; }
.gen { margin-left: auto; padding: 2px 6px; background: #172554; color: #38bdf8; border: 1px solid #38bdf8; border-radius: 4px; cursor: pointer; font-size: 10px; flex-shrink: 0; }
.gen:hover { background: #1d4ed8; color: #fff; }
.tag { font-size: 10px; padding: 1px 5px; border-radius: 3px; background: #334155; color: #bae6fd; flex-shrink: 0; }
.sm-cols { border-top: 1px solid #334155; padding: 6px 8px; display: flex; flex-direction: column; gap: 4px; max-height: 160px; overflow: auto; }
.sm-col { display: flex; align-items: center; gap: 6px; font-size: 11px; }
.mono { color: #fbbf24; font-family: monospace; } .dim { color: #64748b; }
.tname, .lbl, .rel-txt { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pk { font-size: 9px; color: #f472b6; border: 1px solid #f472b6; border-radius: 3px; padding: 0 3px; flex-shrink: 0; }
.sm-empty { padding: 14px 8px; color: #64748b; text-align: center; }
.sm-rel { border-top: 1px solid #1e293b; padding: 8px; display: flex; flex-direction: column; gap: 6px; max-height: 210px; overflow: auto; }
.sm-rel-head { display: flex; justify-content: space-between; align-items: center; font-weight: 600; }
.sub { padding: 3px 7px; background: #1e293b; color: #bae6fd; border: 1px solid #334155; border-radius: 4px; cursor: pointer; font-size: 11px; }
.sm-rel-item { display: flex; align-items: center; gap: 6px; background: #1e293b; border-radius: 6px; padding: 6px 8px; }
.del { border: none; background: transparent; color: #94a3b8; cursor: pointer; } .del:hover { color: #f87171; }
.sm-toast { position: fixed; left: 250px; bottom: 20px; z-index: 80; background: #0f172a; color: #38bdf8; border: 1px solid #38bdf8; padding: 6px 12px; border-radius: 6px; font-size: 12px; }
.modal-mask { position: fixed; inset: 0; background: rgba(15, 23, 42, 0.6); display: flex; align-items: center; justify-content: center; z-index: 50; }
.modal-box { width: 320px; background: #fff; color: #0f172a; padding: 16px; border-radius: 8px; display: flex; flex-direction: column; gap: 10px; font-size: 13px; }
.modal-box.wide { width: 540px; }
.modal-box label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; }
.modal-box select, .modal-box textarea { padding: 6px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 12px; }
.ddl-input { height: 220px; font-family: monospace; resize: vertical; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; }
.modal-actions button { padding: 5px 12px; border: 1px solid #cbd5e1; border-radius: 4px; cursor: pointer; }
.modal-actions button.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
</style>
