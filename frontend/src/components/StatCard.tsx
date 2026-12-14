import React from 'react'
import clsx from 'clsx'

interface StatCardProps {
  label: string
  value: number | string
  icon?: React.ReactNode
  color?: 'blue' | 'red' | 'orange' | 'yellow' | 'green' | 'gray'
  subtitle?: string
}

const colorMap = {
  blue: 'bg-blue-50 text-blue-700 border-blue-200',
  red: 'bg-red-50 text-red-700 border-red-200',
  orange: 'bg-orange-50 text-orange-700 border-orange-200',
  yellow: 'bg-yellow-50 text-yellow-700 border-yellow-200',
  green: 'bg-green-50 text-green-700 border-green-200',
  gray: 'bg-gray-50 text-gray-700 border-gray-200',
}

export default function StatCard({ label, value, icon, color = 'blue', subtitle }: StatCardProps) {
  return (
    <div className={clsx('rounded-xl border p-5 flex items-center gap-4', colorMap[color])}>
      {icon && (
        <div className="text-current opacity-80 flex-shrink-0">
          {icon}
        </div>
      )}
      <div>
        <div className="text-2xl font-bold">{value}</div>
        <div className="text-sm font-medium opacity-80">{label}</div>
        {subtitle && <div className="text-xs opacity-60 mt-0.5">{subtitle}</div>}
      </div>
    </div>
  )
}
