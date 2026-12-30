export default function LoadingSkeleton({ variant = 'text', count = 1 }) {
  const elements = Array.from({ length: count })

  if (variant === 'card') {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {elements.map((_, i) => (
          <div key={i} className="theme-card p-6">
            <div className="flex justify-between items-start gap-4">
              <div className="space-y-3 w-full">
                <div className="h-4 theme-skeleton rounded w-1/2" />
                <div className="h-8 theme-skeleton rounded w-3/4" />
                <div className="h-4 theme-skeleton rounded w-1/3" />
              </div>
              <div className="w-12 h-12 theme-skeleton rounded-xl shrink-0" />
            </div>
          </div>
        ))}
      </div>
    )
  }

  if (variant === 'chart') {
    return (
      <div className="theme-card p-6 h-[400px] flex flex-col">
        <div className="h-6 theme-skeleton rounded w-1/4 mb-2" />
        <div className="h-4 theme-skeleton rounded w-1/3 mb-8" />
        <div className="flex-1 theme-skeleton rounded-xl" />
      </div>
    )
  }

  if (variant === 'table') {
    return (
      <div className="theme-card overflow-hidden">
        <div
          className="h-12 flex items-center px-6 gap-4"
          style={{ borderBottom: '1px solid var(--border-color)', background: 'var(--bg-secondary)' }}
        >
          {[0, 1, 2, 3].map((idx) => (
            <div key={idx} className="h-4 theme-skeleton rounded w-1/4" />
          ))}
        </div>
        {elements.map((_, i) => (
          <div
            key={i}
            className="h-16 flex items-center px-6 gap-4"
            style={{ borderBottom: '1px solid var(--border-color)' }}
          >
            {[0, 1, 2, 3].map((idx) => (
              <div key={idx} className="h-4 theme-skeleton rounded w-1/4" />
            ))}
          </div>
        ))}
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {elements.map((_, i) => (
        <div key={i} className="h-4 theme-skeleton rounded w-full" />
      ))}
    </div>
  )
}
