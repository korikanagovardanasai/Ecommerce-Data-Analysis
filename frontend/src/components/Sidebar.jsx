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
  ];

  const sidebarClasses = `
    fixed inset-y-0 left-0 z-50 flex flex-col bg-white border-r border-gray-200
    transition-all duration-300 transform lg:translate-x-0
    ${open ? 'translate-x-0' : '-translate-x-full'}
    ${collapsed ? 'w-20' : 'w-72'}
  `;

  return (
    <aside className={sidebarClasses}>
      {/* Header */}
      <div className="flex items-center justify-between h-16 px-4 border-b border-gray-200">
        <div className="flex items-center gap-2 overflow-hidden">
          <Sparkles className="w-8 h-8 text-primary-600 shrink-0" />
          {!collapsed && <span className="text-xl font-bold text-gray-900 truncate">AI Platform</span>}
        </div>
        <button onClick={onClose} className="p-2 -mr-2 text-gray-500 lg:hidden hover:text-gray-900">
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Navigation */}
      <div className="flex-1 overflow-y-auto py-4">
        <nav className="space-y-6 px-3">
          {navigation.map((group) => (
            <div key={group.section}>
              {!collapsed && (
                <h3 className="px-3 text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
                  {group.section}
                </h3>
              )}
              <div className="space-y-1">
                {group.items.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) => `
                      flex items-center gap-3 px-3 py-2 rounded-lg transition-colors group relative
                      ${isActive
                        ? 'bg-primary-50 text-primary-700'
                        : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
                      }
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
      <div className="p-4 border-t border-gray-200 hidden lg:block">
        <button
          onClick={onToggleCollapse}
          className="flex items-center justify-center w-full p-2 text-gray-500 rounded-lg hover:bg-gray-100 hover:text-gray-900 transition-colors"
        >
          {collapsed ? <ChevronRight className="w-5 h-5" /> : <ChevronLeft className="w-5 h-5" />}
        </button>
      </div>
    </aside>
  );
}
