import React, { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import { projectsApi, documentsApi } from '../services/api'
import { DocStatusBadge } from '../components/SeverityBadge'
import {
  Upload, Play, FileText, RefreshCw, Trash2, Download,
  AlertTriangle, CheckCircle, ChevronRight, X
} from 'lucide-react'
import type { DocumentType } from '../types'

const DOC_TYPES: { value: DocumentType; label: string }[] = [
  { value: 'dpr', label: 'DPR Main Report' },
  { value: 'technical_schedule', label: 'Technical Schedule' },
  { value: 'boq', label: 'Bill of Quantities' },
  { value: 'cost_estimate', label: 'Cost Estimate' },
  { value: 'gad', label: 'GAD/Drawing' },
  { value: 'survey_report', label: 'Survey Report' },
  { value: 'irc_code', label: 'IRC Code' },
  { value: 'morth_spec', label: 'MoRTH Specification' },
  { value: 'nhai_circular', label: 'NHAI Circular' },
  { value: 'supporting', label: 'Supporting Document' },
  { value: 'other', label: 'Other' },
]

export default function ProjectDetail() {
  const { id } = useParams<{ id: string }>()
  const qc = useQueryClient()
  const [dragOver, setDragOver] = useState(false)
  const [uploadQueue, setUploadQueue] = useState<{ file: File; type: DocumentType }[]>([])

  const { data: project, isLoading } = useQuery(['project', id], () => projectsApi.get(id!))
  const { data: documents = [], refetch: refetchDocs } = useQuery(
    ['documents', id],
    () => documentsApi.list(id!),
    { refetchInterval: 3000 }
  )
  const { data: status } = useQuery(
    ['analysis-status', id],
    () => projectsApi.getAnalysisStatus(id!),
    { refetchInterval: project?.status === 'processing' ? 2000 : false }
  )

  const uploadMut = useMutation(
    () => documentsApi.upload(id!, uploadQueue.map(u => u.file), uploadQueue.map(u => u.type)),
    {
      onSuccess: () => {
        qc.invalidateQueries(['documents', id])
        setUploadQueue([])
      },
    }
  )

  const analyzeMut = useMutation(() => projectsApi.triggerAnalysis(id!), {
    onSuccess: () => {
      qc.invalidateQueries(['project', id])
      qc.invalidateQueries(['analysis-status', id])
    },
  })

  const deleteMut = useMutation(
    (docId: string) => documentsApi.delete(id!, docId),
    { onSuccess: () => qc.invalidateQueries(['documents', id]) }
  )

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragOver(false)
    const files = Array.from(e.dataTransfer.files)
    setUploadQueue(prev => [...prev, ...files.map(f => ({ file: f, type: 'other' as DocumentType }))])
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || [])
    setUploadQueue(prev => [...prev, ...files.map(f => ({ file: f, type: 'other' as DocumentType }))])
    e.target.value = ''
  }

  const updateType = (idx: number, type: DocumentType) => {
    setUploadQueue(prev => prev.map((item, i) => i === idx ? { ...item, type } : item))
  }

  const removeFromQueue = (idx: number) => {
    setUploadQueue(prev => prev.filter((_, i) => i !== idx))
  }

  if (isLoading) return <div className="text-center py-16 text-gray-400">Loading...</div>
  if (!project) return <div className="text-center py-16 text-red-500">Project not found</div>

  const analyzedCount = documents.filter(d => d.status === 'analyzed').length
  const canAnalyze = analyzedCount > 0 && project.status !== 'processing'

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-sm text-gray-500">
        <Link to="/projects" className="hover:text-nhai-blue">Projects</Link>
        <ChevronRight size={14} />
        <span className="text-gray-900 font-medium">{project.name}</span>
      </div>

      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-nhai-blue">{project.name}</h1>
          <div className="flex gap-3 mt-1 text-sm text-gray-500">
            {project.highway_number && <span>🛣 {project.highway_number}</span>}
            {project.state && <span>📍 {project.state}</span>}
            {project.chainage_start && project.chainage_end && (
              <span>📏 {project.chainage_start} to {project.chainage_end}</span>
            )}
          </div>
        </div>
        <div className="flex gap-2">
          {project.status === 'analyzed' && (
            <>
              <Link
                to={`/projects/${id}/observations`}
                className="btn-secondary flex items-center gap-2 text-sm"
              >
                <AlertTriangle size={15} /> Observations ({project.observation_count})
              </Link>
              <Link
                to={`/projects/${id}/evidence`}
                className="btn-secondary flex items-center gap-2 text-sm"
              >
                <FileText size={15} /> Evidence Viewer
              </Link>
            </>
          )}
          <button
            onClick={() => analyzeMut.mutate()}
            disabled={!canAnalyze || analyzeMut.isLoading}
            className="btn-primary flex items-center gap-2 text-sm"
          >
            <Play size={15} />
            {project.status === 'processing' ? 'Analyzing...' : 'Run Analysis'}
          </button>
        </div>
      </div>

      {/* Analysis status */}
      {project.status === 'processing' && (
        <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 flex items-center gap-3">
          <RefreshCw size={18} className="text-blue-600 animate-spin" />
          <div>
            <div className="font-medium text-blue-900 text-sm">Analysis in progress...</div>
            <div className="text-blue-700 text-xs">
              Processing {analyzedCount} documents. This may take a few minutes.
            </div>
          </div>
        </div>
      )}
      {project.status === 'analyzed' && (
        <div className="bg-green-50 border border-green-200 rounded-xl p-4 flex items-center gap-3">
          <CheckCircle size={18} className="text-green-600" />
          <div>
            <div className="font-medium text-green-900 text-sm">Analysis complete</div>
            <div className="text-green-700 text-xs">
              {status?.observation_count || project.observation_count} observations generated
              {(status?.critical_count || 0) > 0 && (
                <span className="text-red-600 font-medium ml-2">
                  ({status?.critical_count} critical)
                </span>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Upload area */}
      <div className="card">
        <h2 className="font-semibold text-gray-900 mb-4">Upload Documents</h2>
        <div
          onDragOver={e => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          className={`border-2 border-dashed rounded-xl p-8 text-center transition-colors ${
            dragOver ? 'border-nhai-blue bg-blue-50' : 'border-gray-300 bg-gray-50'
          }`}
        >
          <Upload className="mx-auto text-gray-400 mb-2" size={32} />
          <p className="text-gray-600 text-sm mb-1">Drop files here or click to browse</p>
          <p className="text-gray-400 text-xs">PDF, DOCX, XLSX, CSV supported</p>
          <label className="btn-secondary mt-3 inline-block cursor-pointer text-sm">
            Browse Files
            <input type="file" multiple className="hidden" onChange={handleFileSelect}
              accept=".pdf,.docx,.doc,.xlsx,.xls,.csv,.txt" />
          </label>
        </div>

        {/* Upload queue */}
        {uploadQueue.length > 0 && (
          <div className="mt-4 space-y-2">
            <h3 className="text-sm font-medium text-gray-700">Files to upload:</h3>
            {uploadQueue.map((item, idx) => (
              <div key={idx} className="flex items-center gap-3 p-2 bg-gray-50 rounded-lg">
                <FileText size={16} className="text-gray-400 flex-shrink-0" />
                <span className="text-sm text-gray-700 flex-1 truncate">{item.file.name}</span>
                <select
                  value={item.type}
                  onChange={e => updateType(idx, e.target.value as DocumentType)}
                  className="text-xs border border-gray-300 rounded px-2 py-1"
                >
                  {DOC_TYPES.map(t => (
                    <option key={t.value} value={t.value}>{t.label}</option>
                  ))}
                </select>
                <button onClick={() => removeFromQueue(idx)} className="text-gray-400 hover:text-red-500">
                  <X size={15} />
                </button>
              </div>
            ))}
            <button
              onClick={() => uploadMut.mutate()}
              disabled={uploadMut.isLoading}
              className="btn-primary text-sm"
            >
              {uploadMut.isLoading ? 'Uploading...' : `Upload ${uploadQueue.length} file(s)`}
            </button>
          </div>
        )}
      </div>

      {/* Documents table */}
      <div className="card">
        <h2 className="font-semibold text-gray-900 mb-4">
          Documents ({documents.length})
        </h2>
        {documents.length === 0 ? (
          <p className="text-gray-400 text-sm text-center py-6">No documents uploaded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left border-b border-gray-200">
                  <th className="pb-2 font-semibold text-gray-600">Filename</th>
                  <th className="pb-2 font-semibold text-gray-600">Type</th>
                  <th className="pb-2 font-semibold text-gray-600">Status</th>
                  <th className="pb-2 font-semibold text-gray-600">Extraction</th>
                  <th className="pb-2 font-semibold text-gray-600">Pages</th>
                  <th className="pb-2"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {documents.map(doc => (
                  <tr key={doc.id} className="hover:bg-gray-50">
                    <td className="py-2 pr-4">
                      <div className="font-medium text-gray-900 truncate max-w-xs">{doc.original_filename}</div>
                      {doc.error_message && (
                        <div className="text-xs text-red-500 mt-0.5 truncate">{doc.error_message}</div>
                      )}
                    </td>
                    <td className="py-2 pr-4 text-gray-600">{doc.document_type.replace('_', ' ')}</td>
                    <td className="py-2 pr-4"><DocStatusBadge status={doc.status} /></td>
                    <td className="py-2 pr-4 text-gray-500">{doc.extraction_method || '—'}</td>
                    <td className="py-2 pr-4 text-gray-500">{doc.page_count ?? '—'}</td>
                    <td className="py-2">
                      <div className="flex gap-1">
                        <a
                          href={`/api/projects/${id}/documents/${doc.id}/download`}
                          className="p-1 text-gray-400 hover:text-nhai-blue rounded"
                          title="Download"
                        >
                          <Download size={14} />
                        </a>
                        <button
                          onClick={() => deleteMut.mutate(doc.id)}
                          className="p-1 text-gray-400 hover:text-red-500 rounded"
                          title="Delete"
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
