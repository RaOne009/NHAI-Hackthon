import React from 'react'
import { useQuery } from 'react-query'
import { Link } from 'react-router-dom'
import { projectsApi, healthApi } from '../services/api'
import StatCard from '../components/StatCard'
import {
  FolderOpen, FileText, AlertTriangle, CheckCircle,
  AlertCircle, Info, ArrowRight, Wifi, WifiOff, BarChart2
} from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell
} from 'recharts'
import { formatDistanceToNow } from 'date-fns'

export default function Dashboard() {
  const { data: projects = [] } = useQuery('projects', projectsApi.list)
  const { data: health } = useQuery('health', healthApi.check, { retry: false })

  const totalDocs = projects.reduce((s, p) => s + (p.document_count || 0), 0)
  const totalObs = projects.reduce((s, p) => s + (p.observation_count || 0), 0)
  const analyzedProjects = projects.filter(p => p.status === 'analyzed').length

  const chartData = [
    { name: 'Critical', value: 0, color: '#DC2626' },
    { name: 'Major', value: 0, color: '#EA580C' },
    { name: 'Minor', value: 0, color: '#CA8A04' },
    { name: 'Advisory', value: 0, color: '#2563EB' },
  ]

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-nhai-blue">Dashboard</h1>
          <p className="text-gray-500 text-sm mt-1">
            NHAI AI-Powered DPR Review & Validation System
          </p>
        </div>
        <div className="flex items-center gap-2 text-sm">
          {health ? (
            <span className="flex items-center gap-1.5 text-green-700 bg-green-50 px-3 py-1 rounded-full border border-green-200">
              <Wifi size={14} /> Backend Connected
            </span>
          ) : (
            <span className="flex items-center gap-1.5 text-red-700 bg-red-50 px-3 py-1 rounded-full border border-red-200">
              <WifiOff size={14} /> Backend Offline
            </span>
          )}
          {health?.azure_di && (
            <span className="text-blue-700 bg-blue-50 px-3 py-1 rounded-full border border-blue-200 text-xs">
              Azure DI Active
            </span>
          )}
          {health?.llm_configured && (
            <span className="text-purple-700 bg-purple-50 px-3 py-1 rounded-full border border-purple-200 text-xs">
              LLM: {health.llm_model}
            </span>
          )}
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard
          label="Total Projects"
          value={projects.length}
          icon={<FolderOpen size={28} />}
          color="blue"
        />
        <StatCard
          label="Documents Uploaded"
          value={totalDocs}
          icon={<FileText size={28} />}
          color="gray"
        />
        <StatCard
          label="Observations Generated"
          value={totalObs}
          icon={<AlertTriangle size={28} />}
          color="orange"
        />
        <StatCard
          label="Analyses Complete"
          value={analyzedProjects}
          icon={<CheckCircle size={28} />}
          color="green"
        />
      </div>

      {/* Projects list + chart */}
      <div className="grid grid-cols-3 gap-6">
        <div className="col-span-2 card">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-900">Recent Projects</h2>
            <Link to="/projects" className="text-nhai-blue text-sm hover:underline flex items-center gap-1">
              View all <ArrowRight size={14} />
            </Link>
          </div>
          <div className="space-y-3">
            {projects.length === 0 ? (
              <div className="text-center py-8 text-gray-400">
                <FolderOpen size={40} className="mx-auto mb-2 opacity-30" />
                <p>No projects yet. <Link to="/projects" className="text-nhai-blue hover:underline">Create one</Link></p>
              </div>
            ) : (
              projects.slice(0, 6).map(project => (
                <Link
                  key={project.id}
                  to={`/projects/${project.id}`}
                  className="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-blue-50 transition-colors"
                >
                  <div>
                    <div className="font-medium text-sm text-gray-900">{project.name}</div>
                    <div className="text-xs text-gray-500 mt-0.5">
                      {project.highway_number || 'No highway'} •{' '}
                      {formatDistanceToNow(new Date(project.created_at), { addSuffix: true })}
                    </div>
                  </div>
                  <div className="flex items-center gap-3 text-xs text-gray-500">
                    <span>{project.document_count} docs</span>
                    <span className={`px-2 py-0.5 rounded-full font-medium ${
                      project.status === 'analyzed' ? 'bg-green-100 text-green-700' :
                      project.status === 'processing' ? 'bg-blue-100 text-blue-700' :
                      project.status === 'failed' ? 'bg-red-100 text-red-700' :
                      'bg-gray-100 text-gray-700'
                    }`}>
                      {project.status}
                    </span>
                  </div>
                </Link>
              ))
            )}
          </div>
        </div>

        {/* Severity summary chart */}
        <div className="card">
          <h2 className="font-semibold text-gray-900 mb-4">Observation Severity</h2>
          {totalObs === 0 ? (
            <div className="flex flex-col items-center justify-center h-40 text-gray-400">
              <BarChart2 size={36} className="opacity-30 mb-2" />
              <p className="text-sm">Run analysis to see observations</p>
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={180}>
              <BarChart data={chartData} margin={{ top: 0, right: 0, bottom: 0, left: -20 }}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                  {chartData.map((entry, index) => (
                    <Cell key={index} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* AI disclaimer */}
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex gap-3">
        <AlertCircle className="text-amber-600 flex-shrink-0 mt-0.5" size={18} />
        <div className="text-sm text-amber-800">
          <strong>Important Disclaimer:</strong> All findings generated by this system are AI-assisted
          and must be verified by qualified highway engineers before any corrective action is taken.
          Observations are labelled with their validation method (deterministic/AI-generated) and
          confidence levels. This system does not replace expert engineering judgment.
        </div>
      </div>
    </div>
  )
}
