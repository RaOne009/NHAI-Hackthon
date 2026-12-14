import React from 'react'
import { useParams } from 'react-router-dom'
import { useQuery } from 'react-query'
import { projectsApi, observationsApi, reportsApi } from '../services/api'
import { Download, FileText, Table, FileJson, Shield, AlertTriangle } from 'lucide-react'
import { SeverityBadge } from '../components/SeverityBadge'

export default function Reports() {
  const { id } = useParams<{ id: string }>()
  const { data: project } = useQuery(['project', id], () => projectsApi.get(id!))
  const { data: summary } = useQuery(['obs-summary', id], () => observationsApi.getSummary(id!))
  const { data: observations = [] } = useQuery(['observations', id, {}], () =>
    observationsApi.list(id!)
  )

  if (!project) return <div className="text-center py-16 text-gray-400">Loading...</div>

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-nhai-blue">Reports</h1>
        <p className="text-sm text-gray-500 mt-0.5">{project.name}</p>
      </div>

      {/* Disclaimer */}
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex gap-3">
        <Shield className="text-amber-600 flex-shrink-0" size={18} />
        <div className="text-sm text-amber-800">
          <strong>Important:</strong> These reports contain AI-generated findings. All observations
          are labelled as AI-generated and subject to mandatory expert review. Reports should be
          used as a starting point for detailed engineering review, not as final findings.
        </div>
      </div>

      {/* Download cards */}
      <div className="grid grid-cols-3 gap-4">
        <div className="card text-center hover:shadow-md transition-shadow">
          <div className="w-12 h-12 bg-red-50 rounded-xl flex items-center justify-center mx-auto mb-3">
            <FileText className="text-red-600" size={24} />
          </div>
          <h3 className="font-semibold text-gray-900 mb-1">PDF Report</h3>
          <p className="text-xs text-gray-500 mb-4">
            Formatted report with observations, evidence, and recommendations
          </p>
          <button
            onClick={() => reportsApi.downloadPdf(id!)}
            disabled={!summary?.total}
            className="btn-primary w-full flex items-center justify-center gap-2 text-sm"
          >
            <Download size={14} /> Download PDF
          </button>
        </div>

        <div className="card text-center hover:shadow-md transition-shadow">
          <div className="w-12 h-12 bg-green-50 rounded-xl flex items-center justify-center mx-auto mb-3">
            <Table className="text-green-600" size={24} />
          </div>
          <h3 className="font-semibold text-gray-900 mb-1">Excel Report</h3>
          <p className="text-xs text-gray-500 mb-4">
            Tabular format with all observations, severity summary, and filter support
          </p>
          <button
            onClick={() => reportsApi.downloadExcel(id!)}
            disabled={!summary?.total}
            className="btn-primary w-full flex items-center justify-center gap-2 text-sm"
          >
            <Download size={14} /> Download Excel
          </button>
        </div>

        <div className="card text-center hover:shadow-md transition-shadow">
          <div className="w-12 h-12 bg-blue-50 rounded-xl flex items-center justify-center mx-auto mb-3">
            <FileJson className="text-blue-600" size={24} />
          </div>
          <h3 className="font-semibold text-gray-900 mb-1">JSON Export</h3>
          <p className="text-xs text-gray-500 mb-4">
            Machine-readable structured data for integration with other systems
          </p>
          <button
            onClick={() => reportsApi.downloadJson(id!)}
            disabled={!summary?.total}
            className="btn-primary w-full flex items-center justify-center gap-2 text-sm"
          >
            <Download size={14} /> Download JSON
          </button>
        </div>
      </div>

      {/* Quick summary */}
      {summary && (
        <div className="card">
          <h2 className="font-semibold text-gray-900 mb-4">Report Summary</h2>
          <div className="grid grid-cols-5 gap-4 text-center mb-6">
            {[
              { label: 'Total', value: summary.total, cls: 'text-gray-900' },
              { label: 'Critical', value: summary.critical, cls: 'text-red-600' },
              { label: 'Major', value: summary.major, cls: 'text-orange-600' },
              { label: 'Minor', value: summary.minor, cls: 'text-yellow-600' },
              { label: 'Advisory', value: summary.advisory, cls: 'text-blue-600' },
            ].map(({ label, value, cls }) => (
              <div key={label} className="bg-gray-50 rounded-lg py-3">
                <div className={`text-2xl font-bold ${cls}`}>{value}</div>
                <div className="text-xs text-gray-500">{label}</div>
              </div>
            ))}
          </div>

          <h3 className="font-medium text-gray-700 mb-3 text-sm">By Category</h3>
          <div className="space-y-2">
            {Object.entries(summary.by_category).map(([cat, count]) => (
              <div key={cat} className="flex items-center justify-between text-sm">
                <span className="text-gray-600">{cat.replace(/_/g, ' ')}</span>
                <div className="flex items-center gap-2">
                  <div className="w-32 bg-gray-200 rounded-full h-1.5">
                    <div
                      className="bg-nhai-blue rounded-full h-1.5"
                      style={{ width: `${(count / summary.total) * 100}%` }}
                    />
                  </div>
                  <span className="text-gray-900 font-medium w-6 text-right">{count}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Top critical observations preview */}
      {observations.filter(o => o.severity === 'critical').length > 0 && (
        <div className="card">
          <h2 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <AlertTriangle size={16} className="text-red-500" />
            Critical Observations
          </h2>
          <div className="space-y-3">
            {observations
              .filter(o => o.severity === 'critical')
              .slice(0, 5)
              .map(obs => (
                <div key={obs.id} className="border-l-4 border-l-red-500 pl-4 py-1">
                  <div className="flex items-center gap-2 mb-0.5">
                    <span className="text-xs font-mono text-gray-500">{obs.observation_number}</span>
                    <SeverityBadge severity={obs.severity} />
                  </div>
                  <div className="text-sm font-medium text-gray-900">{obs.title}</div>
                  <div className="text-xs text-gray-600 mt-0.5">{obs.discrepancy}</div>
                </div>
              ))}
          </div>
        </div>
      )}
    </div>
  )
}
