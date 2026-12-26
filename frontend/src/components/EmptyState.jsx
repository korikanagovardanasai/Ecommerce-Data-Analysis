import { Inbox } from 'lucide-react'

export default function EmptyState({ title = "No data found", message, icon: Icon = Inbox, action }) {
  return (
    <div className="flex flex-col items-center justify-center p-8 text-center bg-white border border-gray-100 rounded-xl shadow-sm py-16">
      <div className="w-16 h-16 mb-4 flex items-center justify-center bg-gray-50 text-gray-400 rounded-full">
        <Icon className="w-8 h-8" />
      </div>
      <h3 className="text-lg font-semibold text-gray-900 mb-2">{title}</h3>
      {message && <p className="text-sm text-gray-500 max-w-md mb-6">{message}</p>}
      {action && <div>{action}</div>}
    </div>
  )
}
