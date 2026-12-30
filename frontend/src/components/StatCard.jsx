export default function StatCard({ title, value, subtitle, icon, trend, trendDirection = 'up', className = '' }) {
  return (
    <div className={`theme-card-3d p-6 ${className}`}>
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-medium truncate" style={{ color: 'var(--text-muted)' }}>{title}</p>
          <p className="text-2xl font-bold mt-1 truncate" style={{ color: 'var(--text-primary)' }}>{value}</p>
          {subtitle && <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>{subtitle}</p>}
          {trend && (
            <div
              className="flex items-center mt-2 text-sm font-medium"
              style={{ color: trendDirection === 'up' ? 'var(--success)' : 'var(--danger)' }}
            >
              {trendDirection === 'up' ? '↑' : '↓'} {trend}
            </div>
          )}
        </div>
        {icon && (
          <div
            className="p-3 rounded-xl shrink-0"
            style={{
              background: 'var(--accent-soft)',
              color: 'var(--accent-primary)',
              border: '1px solid var(--border-color)',
              boxShadow: '0 6px 18px -8px var(--accent-glow)',
            }}
          >
            {icon}
          </div>
        )}
      </div>
    </div>
  )
}
