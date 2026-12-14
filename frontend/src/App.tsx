import React from 'react'
import { Routes, Route, Navigate, useParams } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Projects from './pages/Projects'
import ProjectDetail from './pages/ProjectDetail'
import Observations from './pages/Observations'
import EvidenceViewer from './pages/EvidenceViewer'
import Reports from './pages/Reports'

// Wrapper to pass projectId to Layout
function ProjectLayout({ page }: { page: 'detail' | 'observations' | 'evidence' | 'reports' }) {
  const { id } = useParams<{ id: string }>()
  const content =
    page === 'detail' ? <ProjectDetail /> :
    page === 'observations' ? <Observations /> :
    page === 'evidence' ? <EvidenceViewer /> :
    <Reports />
  return <Layout projectId={id}>{content}</Layout>
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Layout><Dashboard /></Layout>} />
      <Route path="/projects" element={<Layout><Projects /></Layout>} />
      <Route path="/projects/:id" element={<ProjectLayout page="detail" />} />
      <Route path="/projects/:id/observations" element={<ProjectLayout page="observations" />} />
      <Route path="/projects/:id/evidence" element={<ProjectLayout page="evidence" />} />
      <Route path="/projects/:id/reports" element={<ProjectLayout page="reports" />} />
      {/* Legacy nav routes with query param redirect */}
      <Route path="/documents" element={<Layout><Projects /></Layout>} />
      <Route path="/analysis" element={<Layout><Projects /></Layout>} />
      <Route path="/validation" element={<Layout><Projects /></Layout>} />
      <Route path="/observations" element={<Layout><Projects /></Layout>} />
      <Route path="/reports" element={<Layout><Projects /></Layout>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
