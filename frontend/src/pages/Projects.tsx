import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from 'react-query'
import { Link, useNavigate } from 'react-router-dom'
import { projectsApi } from '../services/api'
import { Plus, Trash2, Eye, Play, FolderOpen } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import type { Project } from '../types'

export default function Projects() {
  const qc = useQueryClient()
  const navigate = useNavigate()
  const [showCreate, setShowCreate] = useState(false)
  const [form, setForm] = useState({
    name: '', description: '', highway_number: '',
    chainage_start: '', chainage_end: '', state: '',
  })

  const { data: projects = [], isLoading } = useQuery('projects', projectsApi.list)

  const createMut = useMutation(projectsApi.create, {
    onSuccess: (project) => {
      qc.invalidateQueries('projects')
      setShowCreate(false)
      setForm({ name: '', description: '', highway_number: '', chainage_start: '', chainage_end: '', state: '' })
      navigate(`/projects/${project.id}`)
    },
  })

  const deleteMut = useMutation(
    (id: string) => projectsApi.delete(id),
    { onSuccess: () => qc.invalidateQueries('projects') }
  )

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.name.trim()) return
    createMut.mutate(form)
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-nhai-blue">Projects</h1>
        <button onClick={() => setShowCreate(true)} className="btn-primary flex items-center gap-2">
          <Plus size={16} /> New Project
        </button>
      </div>

      {/* Create modal */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 w-full max-w-lg shadow-2xl">
            <h2 className="text-lg font-bold text-nhai-blue mb-4">Create New Project</h2>
            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Project Name *</label>
                <input
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-nhai-blue"
                  value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                  placeholder="e.g. NH-44 Widening Project"
                  required
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Highway Number</label>
                  <input
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-nhai-blue"
                    value={form.highway_number} onChange={e => setForm(f => ({ ...f, highway_number: e.target.value }))}
                    placeholder="e.g. NH-44"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">State</label>
                  <input
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-nhai-blue"
                    value={form.state} onChange={e => setForm(f => ({ ...f, state: e.target.value }))}
                    placeholder="e.g. Telangana"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Start Chainage</label>
                  <input
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-nhai-blue"
                    value={form.chainage_start} onChange={e => setForm(f => ({ ...f, chainage_start: e.target.value }))}
                    placeholder="e.g. 0+000"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">End Chainage</label>
                  <input
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-nhai-blue"
                    value={form.chainage_end} onChange={e => setForm(f => ({ ...f, chainage_end: e.target.value }))}
                    placeholder="e.g. 45+000"
                  />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                <textarea
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-nhai-blue"
                  value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
                  placeholder="Brief project description..."
                  rows={2}
                />
              </div>
              <div className="flex gap-3 pt-2">
                <button type="submit" disabled={createMut.isLoading} className="btn-primary flex-1">
                  {createMut.isLoading ? 'Creating...' : 'Create Project'}
                </button>
                <button type="button" onClick={() => setShowCreate(false)} className="btn-secondary flex-1">
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Project grid */}
      {isLoading ? (
        <div className="text-center py-16 text-gray-400">Loading projects...</div>
      ) : projects.length === 0 ? (
        <div className="card text-center py-16">
          <FolderOpen size={48} className="mx-auto text-gray-300 mb-3" />
          <p className="text-gray-500">No projects yet. Create your first DPR review project.</p>
          <button onClick={() => setShowCreate(true)} className="btn-primary mt-4">
            Create Project
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {projects.map(project => (
            <div key={project.id} className="card hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between mb-3">
                <div>
                  <h3 className="font-semibold text-gray-900 text-sm">{project.name}</h3>
                  {project.highway_number && (
                    <span className="text-xs text-nhai-blue font-medium">{project.highway_number}</span>
                  )}
                </div>
                <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                  project.status === 'analyzed' ? 'bg-green-100 text-green-700' :
                  project.status === 'processing' ? 'bg-blue-100 text-blue-700' :
                  project.status === 'failed' ? 'bg-red-100 text-red-700' :
                  'bg-gray-100 text-gray-600'
                }`}>
                  {project.status}
                </span>
              </div>

              <div className="grid grid-cols-3 gap-2 mb-4 text-center">
                <div className="bg-gray-50 rounded-lg py-2">
                  <div className="text-lg font-bold text-nhai-blue">{project.document_count}</div>
                  <div className="text-xs text-gray-500">Documents</div>
                </div>
                <div className="bg-gray-50 rounded-lg py-2">
                  <div className="text-lg font-bold text-orange-600">{project.observation_count}</div>
                  <div className="text-xs text-gray-500">Observations</div>
                </div>
                <div className="bg-gray-50 rounded-lg py-2">
                  <div className="text-xs text-gray-400 mt-1">
                    {formatDistanceToNow(new Date(project.created_at), { addSuffix: true })}
                  </div>
                  <div className="text-xs text-gray-500">Created</div>
                </div>
              </div>

              <div className="flex gap-2">
                <Link to={`/projects/${project.id}`} className="btn-primary flex-1 text-center text-xs py-1.5 flex items-center justify-center gap-1">
                  <Eye size={13} /> View
                </Link>
                <button
                  onClick={() => deleteMut.mutate(project.id)}
                  className="p-1.5 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                >
                  <Trash2 size={15} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
