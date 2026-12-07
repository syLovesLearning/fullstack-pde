import { apiRequest } from './client'

export type DictOptionColor = 'blue' | 'green' | 'amber' | 'red' | 'gray'

export interface ProjectDictOption {
  value: string
  label: string
  color: DictOptionColor
}

export interface ProjectDictItem {
  id?: string
  project_id?: string
  dict_code: string
  dict_name: string
  description: string
  options: ProjectDictOption[]
  updated_at?: string
}

export async function listProjectDicts(token: string, projectId: string): Promise<ProjectDictItem[]> {
  return apiRequest(`/api/v1/pde/projects/${projectId}/dicts`, { token })
}

export async function upsertProjectDict(
  token: string,
  projectId: string,
  dictCode: string,
  payload: { dict_name: string; description: string; options: ProjectDictOption[] },
): Promise<ProjectDictItem> {
  return apiRequest(`/api/v1/pde/projects/${projectId}/dicts/${encodeURIComponent(dictCode)}`, {
    method: 'PUT',
    token,
    body: payload,
  })
}

export async function deleteProjectDict(token: string, projectId: string, dictCode: string): Promise<{ deleted: boolean }> {
  return apiRequest(`/api/v1/pde/projects/${projectId}/dicts/${encodeURIComponent(dictCode)}`, {
    method: 'DELETE',
    token,
  })
}
