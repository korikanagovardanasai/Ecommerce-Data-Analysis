export function formatCurrency(value) {
  if (value == null) return 'R$ 0.00'
  return `R$ ${Number(value).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

export function formatNumber(value, decimals = 0) {
  if (value == null) return '0'
  return Number(value).toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
}

export function formatPercent(value, decimals = 1) {
  if (value == null) return '0%'
  return `${Number(value).toFixed(decimals)}%`
}

export function formatDate(dateStr) {
  if (!dateStr) return 'N/A'
  return new Date(dateStr).toLocaleDateString('en-US', {
    year: 'numeric', month: 'short', day: 'numeric',
  })
}

export function truncate(str, len = 50) {
  if (!str) return ''
  return str.length > len ? str.substring(0, len) + '...' : str
}

export function getSegmentColor(segment) {
  const colors = {
    'High-Value Loyal': 'bg-emerald-100 text-emerald-800',
    'Potential Loyalist': 'bg-blue-100 text-blue-800',
    'New Customers': 'bg-purple-100 text-purple-800',
    'At-Risk': 'bg-amber-100 text-amber-800',
    'Low-Value Occasional': 'bg-orange-100 text-orange-800',
    'Inactive': 'bg-red-100 text-red-800',
    'default': 'bg-gray-100 text-gray-800',
  }
  return colors[segment] || colors['default']
}

export const CHART_COLORS = [
  '#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
  '#ec4899', '#06b6d4', '#84cc16', '#f97316', '#6366f1',
]
