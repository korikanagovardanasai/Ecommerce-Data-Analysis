export default function ChartCard({ title, subtitle, children, className = '', action }) {
  return (
    <div className={`theme-card-3d flex flex-col ${className}`}>
      <div
        className="flex items-start justify-between px-6 py-5"
        style={{ borderBottom: '1px solid var(--border-color)' }}
      >
        <div>
          <h3 className="text-base font-semibold" style={{ color: 'var(--text-primary)' }}>{title}</h3>
          {subtitle && <p className="text-sm mt-1" style={{ color: 'var(--text-muted)' }}>{subtitle}</p>}
        </div>
        {action && <div className="ml-4">{action}</div>}
      </div>
      <div className="p-6 flex-1 min-h-[300px]">
        {children}
      </div>
    </div>
  )
}
