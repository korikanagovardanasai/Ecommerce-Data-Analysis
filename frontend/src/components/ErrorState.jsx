import { AlertCircle } from 'lucide-react'

export default function ErrorState({ title = 'Something went wrong', message, onRetry }) {
  return (
    <div
      className="flex flex-col items-center justify-center p-8 text-center theme-card py-16"
      style={{ borderColor: 'var(--danger)' }}
    >
      <div
        className="w-16 h-16 mb-4 flex items-center justify-center rounded-full"
        style={{ background: 'rgba(239,68,68,0.14)', color: 'var(--danger)' }}
      >
        <AlertCircle className="w-8 h-8" />
      </div>
      <h3 className="text-lg font-semibold mb-2" style={{ color: 'var(--text-primary)' }}>{title}</h3>
      {message && <p className="text-sm max-w-md mb-6" style={{ color: 'var(--text-muted)' }}>{message}</p>}
      {onRetry && (
        <button
          onClick={onRetry}
          className="px-4 py-2 text-sm font-semibold rounded-lg transition-transform hover:-translate-y-0.5 focus:outline-none focus-visible:ring-2"
          style={{ background: 'var(--danger)', color: '#ffffff' }}
        >
          Try Again
        </button>
      )}
    </div>
  )
}
