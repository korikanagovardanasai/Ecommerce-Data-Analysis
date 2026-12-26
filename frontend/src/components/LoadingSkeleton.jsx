export default function LoadingSkeleton({ variant = 'text', count = 1 }) {
  const elements = Array.from({ length: count });

  if (variant === 'card') {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {elements.map((_, i) => (
          <div key={i} className="bg-white p-6 rounded-xl border border-gray-100 shadow-sm animate-pulse">
            <div className="flex justify-between items-start">
              <div className="space-y-3 w-full">
                <div className="h-4 bg-gray-200 rounded w-1/2"></div>
                <div className="h-8 bg-gray-200 rounded w-3/4"></div>
                <div className="h-4 bg-gray-200 rounded w-1/3"></div>
              </div>
              <div className="w-12 h-12 bg-gray-200 rounded-xl shrink-0 ml-4"></div>
            </div>
          </div>
        ))}
      </div>
    )
  }

  if (variant === 'chart') {
    return (
      <div className="bg-white rounded-xl border border-gray-100 shadow-sm animate-pulse p-6 h-[400px] flex flex-col">
        <div className="h-6 bg-gray-200 rounded w-1/4 mb-2"></div>
        <div className="h-4 bg-gray-200 rounded w-1/3 mb-8"></div>
        <div className="flex-1 bg-gray-100 rounded"></div>
      </div>
    )
  }

  if (variant === 'table') {
    return (
      <div className="bg-white rounded-xl border border-gray-100 shadow-sm animate-pulse overflow-hidden">
        <div className="h-12 bg-gray-50 border-b border-gray-100 flex items-center px-6 gap-4">
          <div className="h-4 bg-gray-200 rounded w-1/4"></div>
          <div className="h-4 bg-gray-200 rounded w-1/4"></div>
          <div className="h-4 bg-gray-200 rounded w-1/4"></div>
          <div className="h-4 bg-gray-200 rounded w-1/4"></div>
        </div>
        {elements.map((_, i) => (
          <div key={i} className="h-16 border-b border-gray-50 flex items-center px-6 gap-4">
            <div className="h-4 bg-gray-200 rounded w-1/4"></div>
            <div className="h-4 bg-gray-200 rounded w-1/4"></div>
            <div className="h-4 bg-gray-200 rounded w-1/4"></div>
            <div className="h-4 bg-gray-200 rounded w-1/4"></div>
          </div>
        ))}
      </div>
    )
  }

  // default: text
  return (
    <div className="space-y-3">
      {elements.map((_, i) => (
        <div key={i} className="h-4 bg-gray-200 rounded animate-pulse w-full"></div>
      ))}
    </div>
  )
}
