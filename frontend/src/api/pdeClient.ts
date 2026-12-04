import { apiRequest } from './client'
import type { PdePageRecord, PdeProjectItem, PdeSchema, PdeVersionItem } from '../types/pde'
import type { PdeOp } from '../utils/pdeOpsApplier'

export interface AiModifyResult {
  mode: 'mutate' | 'query'
  summary: string
  ops: PdeOp[]
  source: 'llm' | 'fallback'
}

export async function listPdeProjects(token: string): Promise<PdeProjectItem[]> {
  return apiRequest('/api/v1/pde/projects', { token })
}

export async function createPdeProject(
  token: string,
  payload: { name: string; description?: string; project_code?: string; seed_default_pages?: boolean },
): Promise<PdeProjectItem> {
  return apiRequest('/api/v1/pde/projects', { method: 'POST', token, body: payload })
}

export async function updatePdeProject(
  token: string,
  projectId: string,
  payload: { name: string; description: string },
): Promise<PdeProjectItem> {
  return apiRequest(`/api/v1/pde/projects/${projectId}`, { method: 'PUT', token, body: payload })
}

export async function deletePdeProject(token: string, projectId: string): Promise<{ deleted: boolean }> {
  return apiRequest(`/api/v1/pde/projects/${projectId}`, { method: 'DELETE', token })
}

export async function listPdePages(token: string, projectId: string): Promise<PdePageRecord[]> {
  return apiRequest(`/api/v1/pde/projects/${projectId}/pages`, { token })
}

export async function savePdePage(
  token: string,
  projectId: string,
  page: PdeSchema,
  sortOrder = 0,
): Promise<PdePageRecord> {
  return apiRequest(`/api/v1/pde/projects/${projectId}/pages/${encodeURIComponent(page.meta.pageId)}`, {
    method: 'PUT',
    token,
    body: {
      page_id: page.meta.pageId,
      parent_page_id: page.meta.parentPageId || null,
      page_name: page.meta.pageName,
      page_kind: page.meta.pageKind,
      route_path: page.meta.routePath,
      version: page.meta.version,
      prd_summary: page.meta.prdSummary,
      schema_json: page,
      sort_order: sortOrder,
    },
  })
}

export async function deletePdePage(
  token: string,
  projectId: string,
  pageId: string,
): Promise<{ deleted: boolean }> {
  return apiRequest(`/api/v1/pde/projects/${projectId}/pages/${encodeURIComponent(pageId)}`, {
    method: 'DELETE',
    token,
  })
}

export async function listPageVersions(
  token: string,
  projectId: string,
  pageId: string,
): Promise<PdeVersionItem[]> {
  return apiRequest(`/api/v1/pde/projects/${projectId}/pages/${encodeURIComponent(pageId)}/versions`, { token })
}

export async function createPageVersion(
  token: string,
  projectId: string,
  pageId: string,
  payload: { version?: string; note?: string },
): Promise<PdeVersionItem> {
  return apiRequest(`/api/v1/pde/projects/${projectId}/pages/${encodeURIComponent(pageId)}/versions`, {
    method: 'POST',
    token,
    body: payload,
  })
}

export async function rollbackPageVersion(
  token: string,
  projectId: string,
  pageId: string,
  versionId: string,
): Promise<PdePageRecord> {
  return apiRequest(
    `/api/v1/pde/projects/${projectId}/pages/${encodeURIComponent(pageId)}/versions/${versionId}/rollback`,
    { method: 'POST', token },
  )
}

export async function aiModifyPdePage(
  token: string,
  projectId: string,
  pageId: string,
  payload: { prompt: string; selected_id: string; focused_snippets?: unknown[]; schema: PdeSchema },
): Promise<AiModifyResult> {
  return apiRequest(`/api/v1/pde/projects/${projectId}/pages/${encodeURIComponent(pageId)}/ai-modify`, {
    method: 'POST',
    token,
    body: payload,
  })
}


export async function createPageFromImage(
  token: string,
  projectId: string,
  payload: { image_base64: string; prompt?: string; parent_page_id?: string | null },
): Promise<{ summary: string; page_schema: PdeSchema; source: 'llm' | 'fallback' }> {
  return apiRequest(`/api/v1/pde/projects/${projectId}/pages/from-image`, {
    method: 'POST',
    token,
    body: payload,
  })
}
