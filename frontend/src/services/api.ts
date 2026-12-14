import axios from 'axios'
import type {
  Project, Document, Observation, ValidationSummary, Page
} from '../types'

const api = axios.create({
  baseURL: '/api',
  timeout: 120_000,
})

// ─── Projects ──────────────────────────────────────────────────────────────

export const projectsApi = {
  list: () => api.get<Project[]>('/projects/').then(r => r.data),
  get: (id: string) => api.get<Project>(`/projects/${id}`).then(r => r.data),
  create: (data: Partial<Project>) => api.post<Project>('/projects/', data).then(r => r.data),
  update: (id: string, data: Partial<Project>) =>
    api.put<Project>(`/projects/${id}`, data).then(r => r.data),
  delete: (id: string) => api.delete(`/projects/${id}`).then(r => r.data),
  triggerAnalysis: (id: string) =>
    api.post(`/projects/${id}/analyze`).then(r => r.data),
  getAnalysisStatus: (id: string) =>
    api.get<{ status: string; observation_count: number; critical_count: number }>(
      `/projects/${id}/analysis-status`
    ).then(r => r.data),
}

// ─── Documents ─────────────────────────────────────────────────────────────

export const documentsApi = {
  list: (projectId: string) =>
    api.get<Document[]>(`/projects/${projectId}/documents/`).then(r => r.data),

  upload: (projectId: string, files: File[], documentTypes: string[]) => {
    const form = new FormData()
    files.forEach(f => form.append('files', f))
    form.append('document_types', documentTypes.join(','))
    return api.post<Document[]>(`/projects/${projectId}/documents/`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then(r => r.data)
  },

  updateType: (projectId: string, docId: string, documentType: string) =>
    api.put<Document>(`/projects/${projectId}/documents/${docId}/type`, { document_type: documentType })
      .then(r => r.data),

  reprocess: (projectId: string, docId: string) =>
    api.post(`/projects/${projectId}/documents/${docId}/reprocess`).then(r => r.data),

  delete: (projectId: string, docId: string) =>
    api.delete(`/projects/${projectId}/documents/${docId}`).then(r => r.data),

  getPages: (projectId: string, docId: string) =>
    api.get<Page[]>(`/projects/${projectId}/documents/${docId}/pages`).then(r => r.data),

  getExtractedText: (projectId: string, docId: string) =>
    api.get(`/projects/${projectId}/documents/${docId}/extracted-text`).then(r => r.data),

  getStructuredData: (projectId: string, docId: string) =>
    api.get(`/projects/${projectId}/documents/${docId}/structured-data`).then(r => r.data),

  getDownloadUrl: (projectId: string, docId: string) =>
    `/api/projects/${projectId}/documents/${docId}/download`,
}

// ─── Observations ──────────────────────────────────────────────────────────

export const observationsApi = {
  list: (
    projectId: string,
    filters: { severity?: string; category?: string; status?: string; search?: string } = {}
  ) => {
    const params = new URLSearchParams()
    if (filters.severity) params.append('severity', filters.severity)
    if (filters.category) params.append('category', filters.category)
    if (filters.status) params.append('status', filters.status)
    if (filters.search) params.append('search', filters.search)
    return api.get<Observation[]>(
      `/projects/${projectId}/observations/?${params}`
    ).then(r => r.data)
  },

  getSummary: (projectId: string) =>
    api.get<ValidationSummary>(`/projects/${projectId}/observations/summary`)
      .then(r => r.data),

  get: (projectId: string, obsId: string) =>
    api.get<Observation>(`/projects/${projectId}/observations/${obsId}`).then(r => r.data),

  update: (projectId: string, obsId: string, data: Partial<Observation>) =>
    api.patch<Observation>(`/projects/${projectId}/observations/${obsId}`, data)
      .then(r => r.data),
}

// ─── Reports ───────────────────────────────────────────────────────────────

export const reportsApi = {
  downloadJson: (projectId: string) =>
    window.open(`/api/projects/${projectId}/reports/json`, '_blank'),
  downloadExcel: (projectId: string) =>
    window.open(`/api/projects/${projectId}/reports/excel`, '_blank'),
  downloadPdf: (projectId: string) =>
    window.open(`/api/projects/${projectId}/reports/pdf`, '_blank'),
}

// ─── Health ────────────────────────────────────────────────────────────────

export const healthApi = {
  check: () => api.get('/health').then(r => r.data),
}

export default api
