import type { EntityField } from '../types/pde'

export interface ReusableFieldPreset {
  id: string
  name: string
  fields: EntityField[]
  createdAt: string
}

const STORAGE_KEY = 'pde_reusable_fields_v1'

export function listReusablePresets(): ReusableFieldPreset[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as ReusableFieldPreset[]) : []
  } catch {
    return []
  }
}

export function saveReusablePreset(name: string, fields: EntityField[]): ReusableFieldPreset[] {
  const list = listReusablePresets()
  const item: ReusableFieldPreset = {
    id: `rf_${Date.now()}`,
    name: name.trim() || '未命名复用字段集',
    fields: JSON.parse(JSON.stringify(fields)),
    createdAt: new Date().toLocaleTimeString(),
  }
  const next = [item, ...list].slice(0, 30)
  localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
  window.dispatchEvent(new CustomEvent('pde-reusable-updated'))
  return next
}

export function deleteReusablePreset(id: string): ReusableFieldPreset[] {
  const next = listReusablePresets().filter((p) => p.id !== id)
  localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
  window.dispatchEvent(new CustomEvent('pde-reusable-updated'))
  return next
}
