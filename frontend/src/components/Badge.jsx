export default function Badge({ children, variant = 'default', className = '' }) {
  const variants = {
    primary: 'bg-primary-50 text-primary-700 ring-primary-600/20',
    success: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
    warning: 'bg-amber-50 text-amber-700 ring-amber-600/20',
    danger: 'bg-red-50 text-red-700 ring-red-600/10',
    info: 'bg-blue-50 text-blue-700 ring-blue-700/10',
    default: 'bg-gray-50 text-gray-600 ring-gray-500/10',
  };

  return (
    <span className={`inline-flex items-center px-2 py-1 text-xs font-medium rounded-md ring-1 ring-inset ${variants[variant]} ${className}`}>
      {children}
    </span>
  )
}
