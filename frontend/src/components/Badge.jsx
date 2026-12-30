export default function Badge({ children, variant = 'default', className = '' }) {
  const styles = {
    primary: { background: 'var(--accent-soft)', color: 'var(--accent-primary)', borderColor: 'var(--border-strong)' },
    success: { background: 'rgba(16,185,129,0.14)', color: 'var(--success)', borderColor: 'rgba(16,185,129,0.3)' },
    warning: { background: 'rgba(245,158,11,0.14)', color: 'var(--warning)', borderColor: 'rgba(245,158,11,0.3)' },
    danger: { background: 'rgba(239,68,68,0.14)', color: 'var(--danger)', borderColor: 'rgba(239,68,68,0.3)' },
    info: { background: 'var(--accent-soft)', color: 'var(--accent-secondary)', borderColor: 'var(--border-color)' },
    default: { background: 'var(--accent-soft)', color: 'var(--text-secondary)', borderColor: 'var(--border-color)' },
  }

  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-md border ${className}`}
      style={styles[variant] || styles.default}
    >
      {children}
    </span>
  )
}
