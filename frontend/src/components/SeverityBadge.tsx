import clsx from 'clsx'
import type { ObservationSeverity, ObservationStatus } from '../types'

export function SeverityBadge({ severity }: { severity: ObservationSeverity }) {
  return (
    <span className={clsx(
      'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold',
      severity === 'critical' && 'bg-red-100 text-red-800',
      severity === 'major' && 'bg-orange-100 text-orange-800',
      severity === 'minor' && 'bg-yellow-100 text-yellow-800',
      severity === 'advisory' && 'bg-blue-100 text-blue-800',
    )}>
      {severity.toUpperCase()}
    </span>
  )
}

export function StatusBadge({ status }: { status: ObservationStatus }) {
  return (
    <span className={clsx(
      'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold',
      status === 'open' && 'bg-gray-100 text-gray-700',
      status === 'accepted' && 'bg-green-100 text-green-800',
      status === 'rejected' && 'bg-red-100 text-red-800',
      status === 'resolved' && 'bg-teal-100 text-teal-800',
      status === 'clarification_requested' && 'bg-purple-100 text-purple-800',
      status === 'inconclusive' && 'bg-gray-100 text-gray-500',
    )}>
      {status.replace('_', ' ').toUpperCase()}
    </span>
  )
}

export function DocStatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    uploaded: 'bg-gray-100 text-gray-700',
    extracting: 'bg-blue-100 text-blue-700',
    extracted: 'bg-cyan-100 text-cyan-700',
    analyzing: 'bg-purple-100 text-purple-700',
    analyzed: 'bg-green-100 text-green-700',
    failed: 'bg-red-100 text-red-700',
  }
  return (
    <span className={clsx(
      'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold',
      colors[status] || 'bg-gray-100 text-gray-700'
    )}>
      {status.toUpperCase()}
    </span>
  )
}
