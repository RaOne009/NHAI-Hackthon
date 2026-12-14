import React, { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import {
  LayoutDashboard, FolderOpen, FileText, BarChart2,
  CheckSquare, Shield, FileDown, ChevronLeft, ChevronRight,
  Activity, Search
} from 'lucide-react'
import clsx from 'clsx'

const NAV_ITEMS = [
  { path: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { path: '/projects', icon: FolderOpen, label: 'Projects' },
  { path: '/documents', icon: FileText, label: 'Documents', projectRequired: true },
  { path: '/analysis', icon: Activity, label: 'DPR Analysis', projectRequired: true },
  { path: '/validation', icon: BarChart2, label: 'Validation Results', projectRequired: true },
  { path: '/evidence', icon: Search, label: 'Evidence Viewer', projectRequired: true },
  { path: '/observations', icon: CheckSquare, label: 'Review', projectRequired: true },
  { path: '/reports', icon: FileDown, label: 'Reports', projectRequired: true },
]

interface LayoutProps {
  children: React.ReactNode
  projectId?: string
}

// Map sidebar paths to actual project routes
const PROJECT_ROUTE_MAP: Record<string, string> = {
  '/documents': '',           // goes to project detail (upload)
  '/analysis': '',            // goes to project detail (run analysis)
  '/validation': '/observations',
  '/evidence': '/evidence',
  '/observations': '/observations',
  '/reports': '/reports',
}

export default function Layout({ children, projectId }: LayoutProps) {
  const location = useLocation()
  const [collapsed, setCollapsed] = useState(false)

  return (
    <div className="flex h-screen overflow-hidden bg-nhai-gray">
      {/* Sidebar */}
      <aside
        className={clsx(
          'flex flex-col bg-nhai-blue transition-all duration-200 shadow-xl',
          collapsed ? 'w-16' : 'w-60'
        )}
      >
        {/* Logo */}
        <div className="flex items-center gap-3 px-4 py-5 border-b border-blue-700">
          <div className="w-8 h-8 bg-nhai-orange rounded-lg flex items-center justify-center flex-shrink-0">
            <Shield size={18} className="text-white" />
          </div>
          {!collapsed && (
            <div>
              <div className="text-white font-bold text-sm leading-tight">NHAI</div>
              <div className="text-blue-200 text-xs">DPR Review System</div>
            </div>
          )}
        </div>

        {/* Nav */}
        <nav className="flex-1 py-4 space-y-1 px-2">
          {NAV_ITEMS.map(item => {
            let href: string
            if (item.projectRequired && projectId) {
              const sub = PROJECT_ROUTE_MAP[item.path] ?? ''
              href = `/projects/${projectId}${sub}`
            } else {
              href = item.path
            }

            const active =
              location.pathname === href ||
              (href !== '/' && location.pathname === href)

            return (
              <Link
                key={item.path}
                to={href}
                className={clsx(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                  active
                    ? 'bg-nhai-orange text-white'
                    : 'text-blue-100 hover:bg-blue-700 hover:text-white'
                )}
                title={collapsed ? item.label : undefined}
              >
                <item.icon size={18} className="flex-shrink-0" />
                {!collapsed && <span>{item.label}</span>}
              </Link>
            )
          })}
        </nav>

        {/* Collapse toggle */}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="flex items-center justify-center p-3 text-blue-200 hover:text-white border-t border-blue-700"
        >
          {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto">
        {/* Top bar */}
        <header className="bg-white border-b border-gray-200 px-6 py-3 flex items-center justify-between shadow-sm">
          <div className="flex items-center gap-2">
            <span className="text-nhai-blue font-semibold text-sm">
              National Highways Authority of India
            </span>
            <span className="text-gray-400">•</span>
            <span className="text-gray-500 text-sm">AI-Powered DPR Review</span>
          </div>
          <div className="text-xs text-orange-600 bg-orange-50 border border-orange-200 px-3 py-1 rounded-full font-medium">
            ⚠ AI-Generated Findings — Expert Review Required
          </div>
        </header>

        <div className="p-6">
          {children}
        </div>
      </main>
    </div>
  )
}
