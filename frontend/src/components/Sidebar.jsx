import { NavLink } from 'react-router-dom'
import {
  LayoutGrid,
  UsersRound,
  Target,
  BarChart3,
  Package,
  Star,
  Truck,
  BrainCircuit,
  ShoppingBag,
  Sparkles,
  Bot,
  ShoppingCart,
  Settings,
  ChevronLeft,
  ChevronRight,
  X,
} from 'lucide-react'

const NAVIGATION = [
  {
    section: 'MAIN',
    items: [
      { name: 'Dashboard', to: '/', icon: LayoutGrid, end: true },
      { name: 'Customer Intelligence', to: '/customers', icon: UsersRound },
      { name: 'Segmentation', to: '/segmentation', icon: Target },
    ],
  },
  {
    section: 'ANALYTICS',
    items: [
      { name: 'Product Analytics', to: '/product-analytics', icon: BarChart3 },
      { name: 'Orders', to: '/orders', icon: Package },
      { name: 'Reviews', to: '/reviews', icon: Star },
      { name: 'Delivery', to: '/delivery', icon: Truck },
    ],
  },
  {
    section: 'AI & ML',
    items: [
      { name: 'ML Insights', to: '/ml-insights', icon: BrainCircuit },
      { name: 'Recommendations', to: '/recommendations', icon: ShoppingBag, sparkle: true },
      { name: 'AI Insights', to: '/ai-insights', icon: Bot },
    ],
  },
  {
    section: 'SYSTEM',
    items: [
      { name: 'Products', to: '/products', icon: ShoppingCart },
      { name: 'Settings', to: '/settings', icon: Settings },
    ],
  },
]

export default function Sidebar({ open, collapsed, onClose, onToggleCollapse }) {
  const sidebarClasses = `
    theme-sidebar fixed inset-y-0 left-0 z-50 flex flex-col
    transform lg:translate-x-0
    ${open ? 'translate-x-0' : '-translate-x-full'}
    ${collapsed ? 'w-20' : 'w-72'}
  `

  return (
    <aside className={sidebarClasses} aria-label="Primary sidebar navigation">
      {/* Header */}
      <div
        className="flex items-center justify-between h-16 px-4 shrink-0"
        style={{ borderBottom: '1px solid var(--border-color)' }}
      >
        <div className={`flex items-center gap-2.5 overflow-hidden ${collapsed ? 'mx-auto' : ''}`}>
          <div
            className="w-9 h-9 rounded-xl flex items-center justify-center shrink-0"
            style={{
              background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
              color: 'var(--text-on-accent)',
              boxShadow: '0 6px 18px -6px var(--accent-glow)',
            }}
          >
            <Sparkles className="w-5 h-5" strokeWidth={2.2} />
          </div>
          {!collapsed && (
            <span className="text-lg font-bold truncate" style={{ color: 'var(--text-primary)' }}>
              Products Data
            </span>
          )}
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close sidebar"
          className="p-2 -mr-2 lg:hidden rounded-lg focus:outline-none focus-visible:ring-2"
          style={{ color: 'var(--text-secondary)', '--tw-ring-color': 'var(--accent-primary)' }}
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Navigation */}
      <div className="flex-1 overflow-y-auto overflow-x-hidden py-4">
        <nav className="space-y-6 px-3" aria-label="Main menu">
          {NAVIGATION.map((group) => (
            <div key={group.section}>
              {!collapsed && (
                <h3
                  className="px-3 text-[11px] font-semibold uppercase tracking-wider mb-2"
                  style={{ color: 'var(--text-muted)' }}
                >
                  {group.section}
                </h3>
              )}
              <div className="space-y-1.5">
                {group.items.map((item) => {
                  const Icon = item.icon
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.end}
                      onClick={onClose}
                      aria-label={item.name}
                      title={collapsed ? item.name : undefined}
                      className={({ isActive }) => `
                        sidebar-link group
                        ${isActive ? 'sidebar-link-active' : 'sidebar-link-inactive'}
                        ${collapsed ? 'justify-center px-0' : ''}
                      `}
                    >
                      {({ isActive }) => (
                        <>
                          <span className="sidebar-active-indicator" aria-hidden="true" />
                          <span className="sidebar-icon-badge" aria-hidden="true">
                            <Icon
                              className="w-[18px] h-[18px]"
                              strokeWidth={isActive ? 2.2 : 1.85}
                            />
                            {item.sparkle && (
                              <span className="sidebar-icon-sparkle">
                                <Sparkles className="w-2.5 h-2.5" strokeWidth={2.5} />
                              </span>
                            )}
                          </span>
                          {!collapsed && (
                            <span className="truncate font-medium">
                              {item.name}
                            </span>
                          )}
                        </>
                      )}
                    </NavLink>
                  )
                })}
              </div>
            </div>
          ))}
        </nav>
      </div>

      {/* Footer / Collapse Toggle */}
      <div className="p-4 hidden lg:block shrink-0" style={{ borderTop: '1px solid var(--border-color)' }}>
        <button
          type="button"
          onClick={onToggleCollapse}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          aria-expanded={!collapsed}
          className="theme-btn-secondary flex items-center justify-center w-full p-2 focus:outline-none focus-visible:ring-2"
          style={{ '--tw-ring-color': 'var(--accent-primary)' }}
        >
          {collapsed ? <ChevronRight className="w-5 h-5" /> : <ChevronLeft className="w-5 h-5" />}
        </button>
      </div>
    </aside>
  )
}
