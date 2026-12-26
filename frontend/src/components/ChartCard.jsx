export default function ChartCard({ title, subtitle, children, className = '', action }) {
  return (
    <div className={`bg-white rounded-xl shadow-sm border border-gray-100 flex flex-col ${className}`}>
      <div className="flex items-start justify-between px-6 py-5 border-b border-gray-100">
        <div>
          <h3 className="text-base font-semibold text-gray-900">{title}</h3>
          {subtitle && <p className="text-sm text-gray-500 mt-1">{subtitle}</p>}
        </div>
        {action && <div className="ml-4">{action}</div>}
      </div>
      <div className="p-6 flex-1 min-h-[300px]">
        {children}
      </div>
    </div>
  )
}
