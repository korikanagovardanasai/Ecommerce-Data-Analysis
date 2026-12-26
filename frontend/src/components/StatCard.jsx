export default function StatCard({ title, value, subtitle, icon, trend, trendDirection = 'up', className = '' }) {
  return (
    <div className={`bg-white rounded-xl shadow-sm border border-gray-100 p-6 ${className}`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500">{title}</p>
          <p className="text-2xl font-bold text-gray-900 mt-1">{value}</p>
          {subtitle && <p className="text-sm text-gray-400 mt-1">{subtitle}</p>}
          {trend && (
            <div className={`flex items-center mt-2 text-sm font-medium ${
              trendDirection === 'up' ? 'text-emerald-600' : 'text-red-600'
            }`}>
              {trendDirection === 'up' ? '↑' : '↓'} {trend}
            </div>
          )}
        </div>
        {icon && (
          <div className="p-3 rounded-xl bg-primary-50 text-primary-600">
            {icon}
          </div>
        )}
      </div>
    </div>
  )
}
