import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard, Users, Layers, Package, ShoppingCart,
  Star, Truck, Brain, Sparkles, Bot, Box, Settings,
  ChevronLeft, ChevronRight, X
} from 'lucide-react'

export default function Sidebar({ open, collapsed, onClose, onToggleCollapse }) {
  const navigation = [
    {
      section: 'MAIN',
      items: [
        { name: 'Dashboard', to: '/', icon: LayoutDashboard },
        { name: 'Customer Intelligence', to: '/customers', icon: Users },
        { name: 'Segmentation', to: '/segmentation', icon: Layers },
      ]
    },
    {
      section: 'ANALYTICS',
      items: [
        { name: 'Product Analytics', to: '/product-analytics', icon: Package },
        { name: 'Orders', to: '/orders', icon: ShoppingCart },
        { name: 'Reviews', to: '/reviews', icon: Star },
        { name: 'Delivery', to: '/delivery', icon: Truck },
      ]
    },
    {
      section: 'AI & ML',
      items: [
        { name: 'ML Insights', to: '/ml-insights', icon: Brain },
        { name: 'Recommendations', to: '/recommendations', icon: Sparkles },
        { name: 'AI Insights', to: '/ai-insights', icon: Bot },
      ]
    },
    {
      section: 'SYSTEM',
      items: [
        { name: 'Products', to: '/products', icon: Box },
        { name: 'Settings', to: '/settings', icon: Settings },
      ]
    }
  ]

  const sidebarClasses = `
    theme-sidebar fixed inset-y-0 left-0 z-50 flex flex-col
    transform lg:translate-x-0
    ${open ? 'translate-x-0' : '-translate-x-full'}
    ${collapsed ? 'w-20' : 'w-72'}
  `

  return (
    <aside className={sidebarClasses}>
      {/* Header */}
      <div
        className="flex items-center justify-between h-16 px-4 shrink-0"
        style={{ borderBottom: '1px solid var(--border-color)' }}
      >
        <div className="flex items-center gap-2.5 overflow-hidden">
          <div
            className="w-9 h-9 rounded-xl flex items-center justify-center shrink-0"
            style={{
              background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
              color: 'var(--text-on-accent)',
              boxShadow: '0 6px 18px -6px var(--accent-glow)',
            }}
          >
            <Sparkles className="w-5 h-5" />
          </div>
          {!collapsed && (
            <span className="text-lg font-bold truncate" style={{ color: 'var(--text-primary)' }}>
              AI Platform
            </span>
          )}
        </div>
        <button
          onClick={onClose}
          aria-label="Close sidebar"
          className="p-2 -mr-2 lg:hidden rounded-lg"
          style={{ color: 'var(--text-secondary)' }}
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Navigation */}
      <div className="flex-1 overflow-y-auto py-4">
        <nav className="space-y-6 px-3">
          {navigation.map((group) => (
            <div key={group.section}>
              {!collapsed && (
                <h3
                  className="px-3 text-[11px] font-semibold uppercase tracking-wider mb-2"
                  style={{ color: 'var(--text-muted)' }}
                >
                  {group.section}
                </h3>
              )}
              <div className="space-y-1">
                {group.items.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={onClose}
                    className={({ isActive }) => `
                      sidebar-link relative
                      ${isActive ? 'sidebar-link-active' : 'sidebar-link-inactive'}
                      ${collapsed ? 'justify-center' : ''}
                    `}
                    title={collapsed ? item.name : undefined}
                  >
                    <item.icon className={`w-5 h-5 shrink-0 ${collapsed ? 'mx-auto' : ''}`} />
                    {!collapsed && <span className="font-medium truncate">{item.name}</span>}
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>
      </div>

      {/* Footer / Toggle */}
      <div className="p-4 hidden lg:block" style={{ borderTop: '1px solid var(--border-color)' }}>
        <button
          onClick={onToggleCollapse}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className="theme-btn-secondary flex items-center justify-center w-full p-2"
        >
          {collapsed ? <ChevronRight className="w-5 h-5" /> : <ChevronLeft className="w-5 h-5" />}
        </button>
      </div>
    </aside>
  )
}
