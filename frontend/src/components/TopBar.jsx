import { useLocation } from 'react-router-dom'
import { Menu, Search } from 'lucide-react'

export default function TopBar({ onMenuClick }) {
  const location = useLocation();
  const pathnames = location.pathname.split('/').filter((x) => x);

  return (
    <header className="sticky top-0 z-30 flex items-center justify-between h-16 px-4 bg-white border-b border-gray-200 sm:px-6 lg:px-8">
      <div className="flex items-center flex-1 gap-4">
        <button
          onClick={onMenuClick}
          className="p-2 -ml-2 text-gray-500 rounded-lg lg:hidden hover:bg-gray-100 hover:text-gray-900 focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          <Menu className="w-6 h-6" />
        </button>

        {/* Breadcrumb */}
        <nav className="hidden sm:flex text-sm font-medium text-gray-500">
          <ol className="flex items-center space-x-2">
            <li>
              <span className="text-gray-900 capitalize">
                {pathnames.length === 0 ? 'Dashboard' : pathnames[0].replace('-', ' ')}
              </span>
            </li>
            {pathnames.length > 1 && (
              <>
                <li>
                  <span className="text-gray-400">/</span>
                </li>
                <li>
                  <span className="text-gray-900 capitalize">
                    {pathnames[1].replace('-', ' ')}
                  </span>
                </li>
              </>
            )}
          </ol>
        </nav>
      </div>

      <div className="flex items-center gap-4">
        {/* Visual Search */}
        <div className="relative hidden sm:block">
          <div className="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none">
            <Search className="w-4 h-4 text-gray-400" />
          </div>
          <input
            type="text"
            className="block w-full py-2 pl-10 pr-3 text-sm border border-gray-300 rounded-lg bg-gray-50 focus:ring-primary-500 focus:border-primary-500"
            placeholder="Search..."
          />
        </div>
        
        {/* User profile placeholder */}
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-bold text-sm">
            US
          </div>
        </div>
      </div>
    </header>
  )
}
