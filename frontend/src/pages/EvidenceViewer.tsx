/**
 * Evidence Viewer
 * Shows each observation with full evidence side-by-side:
 * source document → page → extracted value → discrepancy → clause → action
 *
 * This is a key hackathon requirement:
 * "link every observation to its evidence – the document, chapter, page, table or
 *  drawing reference, the value extracted from the DPR, and the code clause or
 *  requirement relied upon – together with a suggested compliance action"
 */
import React, { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useQuery } from 'react-query'
import { observationsApi, documentsApi } from '../services/api'
import { SeverityBadge } from '../components/SeverityBadge'
import {
  FileText, BookOpen, AlertTriangle, CheckCircle2,
  ArrowRight, Shield, Layers, Hash
} from 'lucide-react'
import type { Observation } from '../types'

const SEV_ORDER = { critical: 0, major: 1, minor: 2, advisory: 3 }

export default function EvidenceViewer() {
  const { id } = useParams<{ id: string }>()
  const [selected, setSelected] = useState<Observation | null>(null)
  const [filterSev, setFilterSev] = useState<string>('')

  const { data: observations = [] } = useQuery(
    ['observations', id, {}],
    () => observationsApi.list(id!)
  )
  const { data: documents = [] } = useQuery(
    ['documents', id],
    () => documentsApi.list(id!)
  )

  const sorted = [...observations]
    .filter(o => !filterSev || o.severity === filterSev)
    .sort((a, b) => SEV_ORDER[a.severity] - SEV_ORDER[b.severity])

  const docMap = Object.fromEntries(documents.map(d => [d.original_filename, d]))

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-nhai-blue">Evidence Viewer</h1>
          <p className="text-sm text-gray-500 mt-0.5">
            Every finding linked to its source document, extracted value, and applicable clause
          </p>
        </div>
        <select
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm"
          value={filterSev}
          onChange={e => setFilterSev(e.target.value)}
        >
          <option value="">All Severities</option>
          <option value="critical">Critical</option>
          <option value="major">Major</option>
          <option value="minor">Minor</option>
          <option value="advisory">Advisory</option>
        </select>
      </div>

      {/* AI disclaimer banner */}
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 flex gap-2 text-sm text-amber-800">
        <Shield size={16} className="flex-shrink-0 mt-0.5 text-amber-600" />
        All observations are AI-generated. Source references and extracted values are provided
        for verification by NHAI engineers. Findings must not be acted upon without expert review.
      </div>

      <div className="grid grid-cols-5 gap-4" style={{ minHeight: '70vh' }}>
        {/* Left: observation list */}
        <div className="col-span-2 space-y-2 overflow-y-auto pr-1" style={{ maxHeight: '75vh' }}>
          {sorted.length === 0 ? (
            <div className="text-center py-16 text-gray-400 text-sm">
              No observations. Run analysis first.
            </div>
          ) : (
            sorted.map(obs => (
              <button
                key={obs.id}
                onClick={() => setSelected(obs)}
                className={`w-full text-left p-3 rounded-lg border transition-all ${
                  selected?.id === obs.id
                    ? 'border-nhai-blue bg-blue-50 shadow-sm'
                    : 'border-gray-200 bg-white hover:border-gray-300 hover:bg-gray-50'
                }`}
              >
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs font-mono text-gray-400">{obs.observation_number}</span>
                  <SeverityBadge severity={obs.severity} />
                </div>
                <div className="text-sm font-medium text-gray-900 leading-snug">{obs.title}</div>
                <div className="text-xs text-gray-500 mt-1">
                  {obs.category.replace(/_/g, ' ')}
                  {obs.source_documents && obs.source_documents.length > 0 && (
                    <span className="ml-2 text-gray-400">
                      · {obs.source_documents.length} source{obs.source_documents.length > 1 ? 's' : ''}
                    </span>
                  )}
                </div>
              </button>
            ))
          )}
        </div>

        {/* Right: evidence panel */}
        <div className="col-span-3 overflow-y-auto" style={{ maxHeight: '75vh' }}>
          {!selected ? (
            <div className="card h-full flex flex-col items-center justify-center text-gray-300">
              <Layers size={48} className="mb-3 opacity-30" />
              <p className="text-sm">Select an observation to view evidence</p>
            </div>
          ) : (
            <EvidencePanel obs={selected} docMap={docMap} />
          )}
        </div>
      </div>
    </div>
  )
}

function EvidencePanel({
  obs,
  docMap,
}: {
  obs: Observation
  docMap: Record<string, any>
}) {
  const borderColors = {
    critical: 'border-t-red-500',
    major: 'border-t-orange-500',
    minor: 'border-t-yellow-500',
    advisory: 'border-t-blue-500',
  }

  return (
    <div className={`card border-t-4 ${borderColors[obs.severity]} space-y-5`}>
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 mb-2 flex-wrap">
          <span className="font-mono text-xs text-gray-500 bg-gray-100 px-2 py-0.5 rounded">
            {obs.observation_number}
          </span>
          <SeverityBadge severity={obs.severity} />
          <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">
            {obs.category.replace(/_/g, ' ')}
          </span>
          {obs.validation_method && (
            <span className={`text-xs px-2 py-0.5 rounded-full ${
              obs.validation_method === 'deterministic'
                ? 'bg-green-50 text-green-700'
                : 'bg-purple-50 text-purple-700'
            }`}>
              {obs.validation_method === 'deterministic' ? '🔢 Deterministic' : '🤖 AI-assisted'}
            </span>
          )}
        </div>
        <h2 className="text-base font-bold text-gray-900">{obs.title}</h2>
        <p className="text-sm text-gray-700 mt-1 leading-relaxed">{obs.description}</p>
      </div>

      {/* ── EVIDENCE SECTION ─────────────────────────────────── */}
      <EvidenceSection label="Extracted Values (Side-by-Side)" icon={<Hash size={14} />}>
        {obs.extracted_values && Object.keys(obs.extracted_values).length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr className="bg-gray-50">
                  <th className="text-left px-3 py-2 text-xs font-semibold text-gray-600 border-b">
                    Document / Source
                  </th>
                  <th className="text-left px-3 py-2 text-xs font-semibold text-gray-600 border-b">
                    Extracted Value
                  </th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(obs.extracted_values).map(([source, value], i) => (
                  <tr key={i} className={i % 2 === 0 ? 'bg-white' : 'bg-gray-50/50'}>
                    <td className="px-3 py-2 font-medium text-gray-700 border-b border-gray-100">
                      {source}
                    </td>
                    <td className={`px-3 py-2 border-b border-gray-100 font-mono text-xs ${
                      i > 0 ? 'text-orange-700 bg-orange-50' : 'text-gray-900'
                    }`}>
                      {String(value)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-gray-400 italic">No structured values extracted</p>
        )}
        {obs.discrepancy && (
          <div className="mt-2 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-800">
            <strong>Discrepancy: </strong>{obs.discrepancy}
          </div>
        )}
      </EvidenceSection>

      {/* Source documents */}
      <EvidenceSection label="Source Documents" icon={<FileText size={14} />}>
        {obs.source_documents && obs.source_documents.length > 0 ? (
          <div className="space-y-2">
            {obs.source_documents.map((src, i) => {
              const doc = docMap[src.document_name]
              return (
                <div key={i} className="border border-gray-200 rounded-lg overflow-hidden">
                  <div className="flex items-center gap-2 px-3 py-2 bg-gray-50 border-b border-gray-200">
                    <FileText size={13} className="text-nhai-blue" />
                    <span className="text-sm font-medium text-gray-900">{src.document_name}</span>
                    {src.page && (
                      <span className="ml-auto text-xs text-gray-500 bg-white border border-gray-200 px-2 py-0.5 rounded">
                        Page {src.page}
                      </span>
                    )}
                    {doc && (
                      <span className="text-xs text-gray-400 bg-gray-100 px-2 py-0.5 rounded">
                        {doc.extraction_method || 'parsed'}
                      </span>
                    )}
                  </div>
                  {src.extract && (
                    <div className="px-3 py-2 bg-yellow-50 text-xs text-gray-700 font-mono leading-relaxed italic border-l-4 border-l-yellow-400">
                      "{src.extract}"
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        ) : (
          <p className="text-sm text-gray-400 italic">No source documents linked</p>
        )}
      </EvidenceSection>

      {/* Applicable clause */}
      {obs.applicable_clause && (
        <EvidenceSection label="Applicable Technical Requirement" icon={<BookOpen size={14} />}>
          <div className="border border-blue-200 rounded-lg overflow-hidden">
            <div className="flex items-center gap-2 px-3 py-2 bg-blue-50 border-b border-blue-200">
              <BookOpen size={13} className="text-blue-600" />
              <span className="text-sm font-bold text-blue-900">{obs.applicable_clause}</span>
              {obs.clause_source && (
                <span className="ml-auto text-xs text-blue-600">{obs.clause_source}</span>
              )}
            </div>
            {obs.clause_text && (
              <div className="px-3 py-2 text-sm text-blue-800 bg-white">
                {obs.clause_text}
              </div>
            )}
          </div>
        </EvidenceSection>
      )}

      {/* Recommended action */}
      {obs.recommended_action && (
        <EvidenceSection label="Recommended Corrective Action" icon={<CheckCircle2 size={14} />}>
          <div className="border border-green-200 rounded-lg px-3 py-3 bg-green-50 text-sm text-green-900 leading-relaxed">
            {obs.recommended_action}
          </div>
        </EvidenceSection>
      )}

      {/* Metadata footer */}
      <div className="border-t pt-3 grid grid-cols-3 gap-2 text-xs text-gray-500">
        <div>
          <span className="font-medium text-gray-700">Confidence</span><br />
          {obs.confidence ? `${(obs.confidence * 100).toFixed(0)}%` : 'N/A'}
        </div>
        <div>
          <span className="font-medium text-gray-700">Expert Review</span><br />
          {obs.expert_review_required ? (
            <span className="text-orange-600 font-medium">Required ⚠</span>
          ) : 'Not required'}
        </div>
        <div>
          <span className="font-medium text-gray-700">Status</span><br />
          {obs.status.replace(/_/g, ' ')}
          {obs.reviewed_by && (
            <span className="block text-gray-400">by {obs.reviewed_by}</span>
          )}
        </div>
      </div>

      {/* Hard disclaimer */}
      <div className="flex gap-2 text-xs text-gray-500 bg-gray-50 border border-gray-200 rounded-lg p-2">
        <Shield size={12} className="flex-shrink-0 mt-0.5 text-gray-400" />
        AI-generated finding. All values extracted automatically from uploaded documents.
        NHAI engineers must independently verify this observation before any corrective action.
      </div>
    </div>
  )
}

function EvidenceSection({
  label,
  icon,
  children,
}: {
  label: string
  icon: React.ReactNode
  children: React.ReactNode
}) {
  return (
    <div>
      <div className="flex items-center gap-1.5 mb-2 text-xs font-semibold text-gray-600 uppercase tracking-wide">
        {icon}
        {label}
      </div>
      {children}
    </div>
  )
}
