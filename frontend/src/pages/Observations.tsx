import React, { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import { observationsApi, reportsApi } from '../services/api'
import { SeverityBadge, StatusBadge } from '../components/SeverityBadge'
import StatCard from '../components/StatCard'
import {
  Search, Filter, Download, AlertTriangle, CheckCircle,
  AlertCircle, Info, ChevronRight, ChevronDown, ChevronUp,
  FileText, Shield
} from 'lucide-react'
import type { ObservationSeverity, ObservationCategory, ObservationStatus, Observation } from '../types'
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts'

const CATEGORIES: ObservationCategory[] = [
  'cross_document', 'boq_validation', 'completeness',
  'technical_compliance', 'geometry', 'structure', 'cost', 'other'
]

const STATUSES: ObservationStatus[] = [
  'open', 'accepted', 'rejected', 'resolved', 'clarification_requested'
]

const SEV_COLORS = {
  critical: '#DC2626',
  major: '#EA580C',
  minor: '#CA8A04',
  advisory: '#2563EB',
}

export default function Observations() {
  const { id } = useParams<{ id: string }>()
  const qc = useQueryClient()
  const [filters, setFilters] = useState<{
    severity?: string; category?: string; status?: string; search: string
  }>({ search: '' })
  const [selected, setSelected] = useState<Observation | null>(null)
  const [reviewForm, setReviewForm] = useState({ status: '', reviewer_notes: '', reviewed_by: '' })

  const { data: summary } = useQuery(['obs-summary', id], () => observationsApi.getSummary(id!))
  const { data: observations = [], isLoading } = useQuery(
    ['observations', id, filters],
    () => observationsApi.list(id!, {
      severity: filters.severity,
      category: filters.category,
      status: filters.status,
      search: filters.search || undefined,
    })
  )

  const updateMut = useMutation(
    (data: { obsId: string; payload: Partial<Observation> }) =>
      observationsApi.update(id!, data.obsId, data.payload),
    {
      onSuccess: () => {
        qc.invalidateQueries(['observations', id])
        qc.invalidateQueries(['obs-summary', id])
        setSelected(null)
      },
    }
  )

  const pieData = summary ? [
    { name: 'Critical', value: summary.critical, color: SEV_COLORS.critical },
    { name: 'Major', value: summary.major, color: SEV_COLORS.major },
    { name: 'Minor', value: summary.minor, color: SEV_COLORS.minor },
    { name: 'Advisory', value: summary.advisory, color: SEV_COLORS.advisory },
  ].filter(d => d.value > 0) : []

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-nhai-blue">Validation Results</h1>
          <p className="text-sm text-gray-500 mt-0.5">
            AI-generated observations — all require expert review
          </p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => reportsApi.downloadPdf(id!)} className="btn-secondary text-sm flex items-center gap-1">
            <Download size={14} /> PDF
          </button>
          <button onClick={() => reportsApi.downloadExcel(id!)} className="btn-secondary text-sm flex items-center gap-1">
            <Download size={14} /> Excel
          </button>
          <button onClick={() => reportsApi.downloadJson(id!)} className="btn-secondary text-sm flex items-center gap-1">
            <Download size={14} /> JSON
          </button>
        </div>
      </div>

      {/* Summary stats */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <StatCard label="Total" value={summary.total} color="gray" icon={<AlertTriangle size={22}/>} />
          <StatCard label="Critical" value={summary.critical} color="red" icon={<AlertCircle size={22}/>} />
          <StatCard label="Major" value={summary.major} color="orange" icon={<AlertTriangle size={22}/>} />
          <StatCard label="Minor" value={summary.minor} color="yellow" icon={<Info size={22}/>} />
          <StatCard label="Advisory" value={summary.advisory} color="blue" icon={<Info size={22}/>} />
        </div>
      )}

      {/* Chart + filters row */}
      <div className="grid grid-cols-4 gap-4">
        {/* Pie chart */}
        <div className="card col-span-1">
          <h3 className="text-sm font-semibold text-gray-700 mb-2">By Severity</h3>
          {pieData.length > 0 ? (
            <ResponsiveContainer width="100%" height={160}>
              <PieChart>
                <Pie data={pieData} dataKey="value" cx="50%" cy="50%" outerRadius={60}>
                  {pieData.map((entry, i) => <Cell key={i} fill={entry.color} />)}
                </Pie>
                <Tooltip />
                <Legend iconSize={10} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-40 flex items-center justify-center text-gray-300 text-sm">No data</div>
          )}
        </div>

        {/* Filters */}
        <div className="card col-span-3 space-y-3">
          <h3 className="text-sm font-semibold text-gray-700">Filters</h3>
          <div className="grid grid-cols-4 gap-3">
            <div className="relative col-span-2">
              <Search size={14} className="absolute left-3 top-2.5 text-gray-400" />
              <input
                className="w-full border border-gray-300 rounded-lg pl-8 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-nhai-blue"
                placeholder="Search observations..."
                value={filters.search}
                onChange={e => setFilters(f => ({ ...f, search: e.target.value }))}
              />
            </div>
            <select
              className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-nhai-blue"
              value={filters.severity || ''}
              onChange={e => setFilters(f => ({ ...f, severity: e.target.value || undefined }))}
            >
              <option value="">All Severities</option>
              <option value="critical">Critical</option>
              <option value="major">Major</option>
              <option value="minor">Minor</option>
              <option value="advisory">Advisory</option>
            </select>
            <select
              className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-nhai-blue"
              value={filters.category || ''}
              onChange={e => setFilters(f => ({ ...f, category: e.target.value || undefined }))}
            >
              <option value="">All Categories</option>
              {CATEGORIES.map(c => (
                <option key={c} value={c}>{c.replace(/_/g, ' ')}</option>
              ))}
            </select>
            <select
              className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-nhai-blue"
              value={filters.status || ''}
              onChange={e => setFilters(f => ({ ...f, status: e.target.value || undefined }))}
            >
              <option value="">All Statuses</option>
              {STATUSES.map(s => (
                <option key={s} value={s}>{s.replace(/_/g, ' ')}</option>
              ))}
            </select>
          </div>
          <div className="text-xs text-gray-500">
            Showing {observations.length} observation(s)
          </div>
        </div>
      </div>

      {/* Observations list */}
      <div className="space-y-3">
        {isLoading ? (
          <div className="text-center py-8 text-gray-400">Loading observations...</div>
        ) : observations.length === 0 ? (
          <div className="card text-center py-8 text-gray-400">
            No observations match the current filters.
          </div>
        ) : (
          observations.map(obs => (
            <ObservationCard
              key={obs.id}
              obs={obs}
              onSelect={setSelected}
            />
          ))
        )}
      </div>

      {/* Detail panel */}
      {selected && (
        <div className="fixed inset-0 bg-black/40 flex justify-end z-50">
          <div className="bg-white w-full max-w-2xl overflow-y-auto shadow-2xl">
            <div className="sticky top-0 bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between">
              <div>
                <div className="font-bold text-nhai-blue">{selected.observation_number}</div>
                <div className="text-sm text-gray-600">{selected.title}</div>
              </div>
              <button onClick={() => setSelected(null)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>

            <div className="p-6 space-y-5">
              {/* Badges */}
              <div className="flex gap-2 flex-wrap">
                <SeverityBadge severity={selected.severity} />
                <StatusBadge status={selected.status} />
                <span className="text-xs bg-gray-100 text-gray-600 px-2.5 py-0.5 rounded-full">
                  {selected.category.replace(/_/g, ' ')}
                </span>
                {selected.validation_method && (
                  <span className="text-xs bg-purple-50 text-purple-700 px-2.5 py-0.5 rounded-full">
                    {selected.validation_method}
                  </span>
                )}
              </div>

              {/* AI disclaimer */}
              <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-xs text-amber-800 flex gap-2">
                <Shield size={14} className="flex-shrink-0 mt-0.5" />
                AI-generated finding. Expert review required before any action.
              </div>

              {/* Description */}
              <div>
                <h3 className="text-sm font-semibold text-gray-700 mb-1">Description</h3>
                <p className="text-sm text-gray-700">{selected.description}</p>
              </div>

              {/* Evidence */}
              {selected.extracted_values && Object.keys(selected.extracted_values).length > 0 && (
                <div>
                  <h3 className="text-sm font-semibold text-gray-700 mb-2">Extracted Values</h3>
                  <div className="bg-gray-50 rounded-lg p-3 space-y-1">
                    {Object.entries(selected.extracted_values).map(([k, v]) => (
                      <div key={k} className="flex justify-between text-sm">
                        <span className="text-gray-600 font-medium">{k}:</span>
                        <span className="text-gray-900">{String(v)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Source documents */}
              {selected.source_documents && selected.source_documents.length > 0 && (
                <div>
                  <h3 className="text-sm font-semibold text-gray-700 mb-2">Source Documents</h3>
                  <div className="space-y-2">
                    {selected.source_documents.map((s, i) => (
                      <div key={i} className="bg-gray-50 rounded-lg p-3 text-sm">
                        <div className="font-medium text-gray-900 flex items-center gap-1">
                          <FileText size={13} />
                          {s.document_name}
                          {s.page && <span className="text-gray-400 font-normal ml-1">(p.{s.page})</span>}
                        </div>
                        {s.extract && (
                          <div className="text-gray-600 text-xs mt-1 italic">"{s.extract}"</div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Clause */}
              {selected.applicable_clause && (
                <div>
                  <h3 className="text-sm font-semibold text-gray-700 mb-1">Applicable Clause</h3>
                  <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm">
                    <div className="font-medium text-blue-900">{selected.applicable_clause}</div>
                    {selected.clause_text && (
                      <div className="text-blue-700 text-xs mt-1">{selected.clause_text}</div>
                    )}
                  </div>
                </div>
              )}

              {/* Recommended action */}
              {selected.recommended_action && (
                <div>
                  <h3 className="text-sm font-semibold text-gray-700 mb-1">Recommended Action</h3>
                  <div className="bg-green-50 border border-green-200 rounded-lg p-3 text-sm text-green-800">
                    {selected.recommended_action}
                  </div>
                </div>
              )}

              {/* Review form */}
              <div className="border-t pt-4">
                <h3 className="text-sm font-semibold text-gray-700 mb-3">Review Action</h3>
                <div className="space-y-3">
                  <div>
                    <label className="text-xs text-gray-600 mb-1 block">Update Status</label>
                    <select
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
                      value={reviewForm.status}
                      onChange={e => setReviewForm(f => ({ ...f, status: e.target.value }))}
                    >
                      <option value="">— keep current —</option>
                      {STATUSES.map(s => (
                        <option key={s} value={s}>{s.replace(/_/g, ' ')}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-xs text-gray-600 mb-1 block">Reviewer Name</label>
                    <input
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
                      placeholder="Engineer name"
                      value={reviewForm.reviewed_by}
                      onChange={e => setReviewForm(f => ({ ...f, reviewed_by: e.target.value }))}
                    />
                  </div>
                  <div>
                    <label className="text-xs text-gray-600 mb-1 block">Review Notes</label>
                    <textarea
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm"
                      rows={3}
                      placeholder="Add review comments..."
                      value={reviewForm.reviewer_notes}
                      onChange={e => setReviewForm(f => ({ ...f, reviewer_notes: e.target.value }))}
                    />
                  </div>
                  <button
                    onClick={() => {
                      const payload: Record<string, string> = {}
                      if (reviewForm.status) payload.status = reviewForm.status
                      if (reviewForm.reviewer_notes) payload.reviewer_notes = reviewForm.reviewer_notes
                      if (reviewForm.reviewed_by) payload.reviewed_by = reviewForm.reviewed_by
                      if (Object.keys(payload).length > 0) {
                        updateMut.mutate({ obsId: selected.id, payload })
                      }
                    }}
                    disabled={updateMut.isLoading}
                    className="btn-primary w-full"
                  >
                    {updateMut.isLoading ? 'Saving...' : 'Save Review'}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function ObservationCard({ obs, onSelect }: { obs: Observation; onSelect: (o: Observation) => void }) {
  const borderColors = {
    critical: 'border-l-red-500',
    major: 'border-l-orange-500',
    minor: 'border-l-yellow-500',
    advisory: 'border-l-blue-500',
  }

  return (
    <div
      className={`card border-l-4 ${borderColors[obs.severity]} cursor-pointer hover:shadow-md transition-shadow`}
      onClick={() => onSelect(obs)}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1 flex-wrap">
            <span className="text-xs font-mono text-gray-500">{obs.observation_number}</span>
            <SeverityBadge severity={obs.severity} />
            <StatusBadge status={obs.status} />
            <span className="text-xs text-gray-500 bg-gray-100 px-2 py-0.5 rounded-full">
              {obs.category.replace(/_/g, ' ')}
            </span>
          </div>
          <div className="font-semibold text-sm text-gray-900">{obs.title}</div>
          <p className="text-xs text-gray-600 mt-1 line-clamp-2">{obs.description}</p>
          {obs.source_documents && obs.source_documents.length > 0 && (
            <div className="text-xs text-gray-400 mt-1 flex items-center gap-1">
              <FileText size={11} />
              {obs.source_documents.map(s => s.document_name).join(', ')}
            </div>
          )}
        </div>
        <div className="flex-shrink-0 text-gray-300">
          <ChevronRight size={16} />
        </div>
      </div>
    </div>
  )
}
