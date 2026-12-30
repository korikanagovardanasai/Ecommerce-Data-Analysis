import { Inbox } from 'lucide-react'

export default function EmptyState({ title = 'No data found', message, icon: Icon = Inbox, action }) {
  return (
    <div className="flex flex-col items-center justify-center p-8 text-center theme-card py-14">
      <div
        className="w-16 h-16 mb-4 flex items-center justify-center rounded-full"
        style={{ background: 'var(--accent-soft)', color: 'var(--accent-primary)', border: '1px solid var(--border-color)' }}
      >
        <Icon className="w-8 h-8" />
      </div>
      <h3 className="text-lg font-semibold mb-2" style={{ color: 'var(--text-primary)' }}>{title}</h3>
      {message && <p className="text-sm max-w-md mb-6" style={{ color: 'var(--text-muted)' }}>{message}</p>}
      {action && <div>{action}</div>}
    </div>
  )
}
