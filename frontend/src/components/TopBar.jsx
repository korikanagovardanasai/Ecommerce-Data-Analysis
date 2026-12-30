import { useLocation } from 'react-router-dom'
import { Menu, Search } from 'lucide-react'
import ThemeSwitcher from './ThemeSwitcher'

export default function TopBar({ onMenuClick }) {
  const location = useLocation()
  const pathnames = location.pathname.split('/').filter((x) => x)

  return (
    <header className="theme-topbar sticky top-0 z-30 flex items-center justify-between h-16 px-4 sm:px-6 lg:px-8">
      <div className="flex items-center flex-1 gap-4 min-w-0">
        <button
          onClick={onMenuClick}
          aria-label="Toggle navigation menu"
          className="p-2 -ml-2 rounded-lg lg:hidden focus:outline-none focus-visible:ring-2"
          style={{ color: 'var(--text-secondary)' }}
        >
          <Menu className="w-6 h-6" />
        </button>

        {/* Breadcrumb */}
        <nav className="hidden sm:flex text-sm font-medium min-w-0" style={{ color: 'var(--text-muted)' }}>
          <ol className="flex items-center space-x-2 truncate">
            <li>
              <span className="capitalize" style={{ color: 'var(--text-primary)' }}>
                {pathnames.length === 0 ? 'Dashboard' : pathnames[0].replace('-', ' ')}
              </span>
            </li>
            {pathnames.length > 1 && (
              <>
                <li>
                  <span style={{ color: 'var(--text-muted)' }}>/</span>
                </li>
                <li>
                  <span className="capitalize" style={{ color: 'var(--accent-primary)' }}>
                    {pathnames[1].replace('-', ' ')}
                  </span>
                </li>
              </>
            )}
          </ol>
        </nav>
      </div>

      <div className="flex items-center gap-2.5 sm:gap-3.5 shrink-0">
        {/* Visual Search */}
        <div className="relative hidden md:block">
          <div className="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none">
            <Search className="w-4 h-4" style={{ color: 'var(--text-muted)' }} />
          </div>
          <input
            type="text"
            className="input py-1.5 pl-9 pr-3 text-sm w-44 lg:w-56"
            placeholder="Search..."
          />
        </div>

        {/* 20-Theme Switcher */}
        <ThemeSwitcher />

        {/* User profile badge */}
        <div
          className="w-9 h-9 rounded-full flex items-center justify-center font-bold text-xs shrink-0"
          style={{
            background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
            color: 'var(--text-on-accent)',
            boxShadow: '0 4px 14px -4px var(--accent-glow)',
          }}
        >
          US
        </div>
      </div>
    </header>
  )
}
