<template>
  <div class="pmm-mask" @click.self="$emit('close')">
    <div class="pmm-modal">
      <header class="pmm-head">
        <strong>🔐 权限矩阵 — {{ page.meta.pageName }}</strong>
        <span class="pmm-sub">登录角色：{{ role }} · 未勾选 = 不限制（向后兼容历史页面）</span>
        <button type="button" class="pmm-close" @click="$emit('close')">✕ 关闭</button>
      </header>
      <div class="pmm-tabs">
        <button type="button" :class="{ active: tab === 'field' }" @click="tab = 'field'">字段权限矩阵</button>
        <button type="button" :class="{ active: tab === 'button' }" @click="tab = 'button'">按钮权限矩阵</button>
      </div>

      <div v-if="tab === 'field'" class="pmm-body">
        <table class="pmm-table">
          <thead>
            <tr>
              <th>字段</th>
              <th v-for="g in GROUPS" :key="'r' + g">👁 可看 · {{ g }}</th>
              <th v-for="g in GROUPS" :key="'w' + g">✏️ 可改 · {{ g }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="f in fields" :key="f.key">
              <td>{{ f.label }}<code class="pmm-key">{{ f.key }}</code></td>
              <td v-for="g in GROUPS" :key="'r' + g" class="pmm-td-chk">
                <input type="checkbox" :checked="f.permissions?.readGroups?.includes(g)" @change="toggleGroup(f, 'readGroups', g)" />
              </td>
              <td v-for="g in GROUPS" :key="'w' + g" class="pmm-td-chk">
                <input type="checkbox" :checked="f.permissions?.writeGroups?.includes(g)" @change="toggleGroup(f, 'writeGroups', g)" />
              </td>
            </tr>
          </tbody>
        </table>
        <p v-if="!fields.length" class="pmm-empty">当前页面无字段契约。</p>
      </div>

      <div v-else class="pmm-body">
        <table class="pmm-table">
          <thead>
            <tr><th>按钮</th><th>来源区块</th><th>allowRoles（可见角色）</th><th>permissionCode（权限点）</th></tr>
          </thead>
          <tbody>
            <tr v-for="row in allButtons" :key="row.uid">
              <td>{{ row.item.label }}</td>
              <td>{{ row.owner }}</td>
              <td class="pmm-roles">
                <label v-for="r in ROLES" :key="r" class="pmm-chk">
                  <input type="checkbox" :checked="row.item.permissions?.allowRoles?.includes(r)" @change="toggleRole(row.item, r)" />{{ r }}
                </label>
              </td>
              <td>
                <input class="pmm-code" :value="row.item.permissions?.permissionCode || ''" placeholder="如 order:approve" @input="setCode(row.item, ($event.target as HTMLInputElement).value)" />
              </td>
            </tr>
          </tbody>
        </table>
        <p v-if="!allButtons.length" class="pmm-empty">当前页面没有 ButtonBar 按钮或 DataTable 行/列操作按钮。</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import type { ActionButtonItem, EntityField, PdeBlock, PdeSchema } from '../types/pde';

// 008b1: 页面/字段/按钮级 RBAC 权限矩阵配置弹窗（就地写入 Schema，保存页面后持久化）
const props = defineProps<{ page: PdeSchema; role: string }>();
defineEmits<{ (e: 'close'): void }>();

const GROUPS = ['public', 'engineering', 'product', 'finance'];
const ROLES = ['admin', 'user', 'readonly'];

const tab = ref<'field' | 'button'>('field');
const fields = computed<EntityField[]>(() => props.page.domainModel.entities[0]?.fields || []);

const toggleGroup = (f: EntityField, key: 'readGroups' | 'writeGroups', g: string) => {
  const perm = f.permissions || (f.permissions = {});
  const list = new Set(perm[key] || []);
  if (list.has(g)) list.delete(g);
  else list.add(g);
  perm[key] = Array.from(list);
};

interface BtnRow { uid: string; item: ActionButtonItem; owner: string }
const collectButtons = (blocks: PdeBlock[], owner: string, out: BtnRow[]) => {
  for (const blk of blocks) {
    if (blk.type === 'ButtonBar') {
      (blk.props?.buttons || []).forEach((b: ActionButtonItem, i: number) => out.push({ uid: `${blk.id}_${i}`, item: b, owner: blk.title }));
    } else if (blk.type === 'DataTable') {
      (blk.props?.rowActions || []).forEach((b: ActionButtonItem, i: number) => out.push({ uid: `${blk.id}_ra_${i}`, item: b, owner: `${blk.title} · 行操作` }));
      Object.entries(blk.props?.columnButtons || {}).forEach(([col, cbs]) =>
        (cbs as ActionButtonItem[]).forEach((b, i) => out.push({ uid: `${blk.id}_cb_${col}_${i}`, item: b, owner: `${blk.title} · 列 ${col}` }))
      );
    } else if (blk.type === 'TabGroup') {
      for (const tb of blk.props?.tabs || []) collectButtons(tb.blocks || [], `${blk.title} / ${tb.label || tb.id}`, out);
    }
  }
};
const allButtons = computed<BtnRow[]>(() => {
  const out: BtnRow[] = [];
  collectButtons(props.page.blocks || [], props.page.meta.pageName, out);
  return out;
});

const toggleRole = (b: ActionButtonItem, r: string) => {
  const perm = b.permissions || (b.permissions = {});
  const list = new Set(perm.allowRoles || []);
  if (list.has(r)) list.delete(r);
  else list.add(r);
  perm.allowRoles = Array.from(list);
};
const setCode = (b: ActionButtonItem, code: string) => {
  (b.permissions || (b.permissions = {})).permissionCode = code || undefined;
};
</script>

<style scoped>
.pmm-mask { position: fixed; inset: 0; z-index: 140; background: rgba(15, 23, 42, 0.55); display: flex; align-items: center; justify-content: center; }
.pmm-modal { width: 880px; max-width: 94vw; max-height: 86vh; overflow: auto; background: #fff; border-radius: 10px; padding: 16px 18px; box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3); }
.pmm-head { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
.pmm-sub { flex: 1; font-size: 12px; color: #64748b; }
.pmm-close { border: none; background: #fee2e2; color: #dc2626; padding: 4px 10px; border-radius: 5px; cursor: pointer; font-size: 12px; }
.pmm-tabs { display: flex; gap: 8px; border-bottom: 1px solid #e2e8f0; margin-bottom: 12px; }
.pmm-tabs button { border: 1px solid #cbd5e1; background: #f8fafc; color: #475569; padding: 6px 14px; border-radius: 6px 6px 0 0; cursor: pointer; font-size: 12px; }
.pmm-tabs button.active { background: #2563eb; color: #fff; border-color: #2563eb; font-weight: 600; }
.pmm-table { width: 100%; border-collapse: collapse; font-size: 12px; }
.pmm-table th, .pmm-table td { border: 1px solid #e2e8f0; padding: 6px 8px; text-align: left; }
.pmm-table th { background: #f8fafc; color: #334155; }
.pmm-key { margin-left: 6px; color: #94a3b8; font-size: 10px; }
.pmm-td-chk { text-align: center; }
.pmm-roles { display: flex; gap: 8px; white-space: nowrap; }
.pmm-chk { display: inline-flex; align-items: center; gap: 3px; font-size: 11px; color: #475569; }
.pmm-code { width: 150px; padding: 4px 8px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 12px; }
.pmm-empty { text-align: center; color: #94a3b8; padding: 18px; font-size: 12px; }
</style>
