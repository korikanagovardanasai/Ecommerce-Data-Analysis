import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { LayoutGrid, List, Info } from 'lucide-react'
import { productsAPI } from '../services/api'
import useApi from '../hooks/useApi'
import { formatNumber } from '../utils/formatters'
import { formatCategoryLabel } from '../utils/productImages'
import { ProductImage, Badge, LoadingSkeleton, EmptyState, ErrorState } from '../components'

const Products = () => {
  const [page, setPage] = useState(1)
  const [pageSize] = useState(12)
  const [viewMode, setViewMode] = useState('grid')
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')

  const { data, loading, error, execute } = useApi(productsAPI.getAll, null, false)
  const { data: categoriesData } = useApi(productsAPI.getCategories)

  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch((prev) => {
        if (prev === searchInput) return prev
        setPage(1)
        return searchInput
      })
    }, 300)
    return () => clearTimeout(timer)
  }, [searchInput])

  useEffect(() => {
    execute({ page, page_size: pageSize, search, category }).catch(() => {})
  }, [page, pageSize, search, category, execute])

  const handleSearch = (e) => {
    e.preventDefault()
    setPage(1)
    setSearch(searchInput)
  }

  const handleCategoryChange = (e) => {
    setCategory(e.target.value)
    setPage(1)
  }

  if (error) {
    return (
      <ErrorState
        message={typeof error === 'string' ? error : (error.message || 'Failed to load products')}
        onRetry={() => execute({ page, page_size: pageSize, search, category })}
      />
    )
  }

  return (
    <div className="container mx-auto px-2 sm:px-4 py-4 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold" style={{ color: 'var(--text-primary)' }}>Products</h1>
          <p className="text-xs mt-1 flex items-center gap-1.5" style={{ color: 'var(--text-muted)' }}>
            <Info className="w-3.5 h-3.5 shrink-0" />
            Category illustrations are representative images (Olist dataset does not include verified SKU photos).
          </p>
        </div>

        <div
          className="inline-flex items-center gap-1 p-1 rounded-xl self-start sm:self-auto"
          style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)' }}
        >
          <button
            type="button"
            onClick={() => setViewMode('grid')}
            aria-label="Grid view"
            aria-pressed={viewMode === 'grid'}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all"
            style={
              viewMode === 'grid'
                ? { background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))', color: 'var(--text-on-accent)' }
                : { color: 'var(--text-secondary)' }
            }
          >
            <LayoutGrid className="w-3.5 h-3.5" />
            Cards
          </button>
          <button
            type="button"
            onClick={() => setViewMode('table')}
            aria-label="Table view"
            aria-pressed={viewMode === 'table'}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all"
            style={
              viewMode === 'table'
                ? { background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))', color: 'var(--text-on-accent)' }
                : { color: 'var(--text-secondary)' }
            }
          >
            <List className="w-3.5 h-3.5" />
            Table
          </button>
        </div>
      </div>

      <div className="theme-card p-4 flex flex-col sm:flex-row gap-3">
        <form onSubmit={handleSearch} className="flex-1 flex gap-2">
          <input
            type="text"
            placeholder="Search products by ID or category..."
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            className="input flex-1 text-sm"
          />
          <button type="submit" className="theme-btn-primary px-4 py-2 text-sm">
            Search
          </button>
        </form>
        <select
          value={category}
          onChange={handleCategoryChange}
          className="input sm:w-64 text-sm"
        >
          <option value="">All Categories</option>
          {(Array.isArray(categoriesData) ? categoriesData : []).map((cat, idx) => {
            const name = typeof cat === 'string' ? cat : (cat.category_name || cat.name || '')
            return name ? (
              <option key={name || idx} value={name}>
                {cat.category_name_english ? formatCategoryLabel(cat.category_name_english) : formatCategoryLabel(name)}
              </option>
            ) : null
          })}
        </select>
      </div>

      {loading && !data ? (
        <LoadingSkeleton variant="card" count={8} />
      ) : !data || data.items.length === 0 ? (
        <EmptyState message="No products matched your filters." />
      ) : (
        <>
          {viewMode === 'grid' ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {data.items.map((product) => (
                <Link
                  key={product.product_id}
                  to={`/products/${product.product_id}`}
                  className="theme-card-3d group flex flex-col overflow-hidden p-3 gap-3"
                >
                  <ProductImage
                    category={product.product_category_name}
                    className="w-full aspect-[16/11]"
                    showLabel
                  />
                  <div className="flex-1 flex flex-col justify-between gap-2 px-1">
                    <div>
                      <Badge variant="primary" className="mb-1.5">
                        {formatCategoryLabel(product.product_category_name)}
                      </Badge>
                      <p
                        className="text-xs font-mono truncate"
                        style={{ color: 'var(--text-secondary)' }}
                        title={product.product_id}
                      >
                        ID: {product.product_id}
                      </p>
                    </div>
                    <div
                      className="pt-2 flex items-center justify-between text-xs"
                      style={{ borderTop: '1px solid var(--border-color)', color: 'var(--text-muted)' }}
                    >
                      <span>Weight: <strong style={{ color: 'var(--text-primary)' }}>{formatNumber(product.product_weight_g)}g</strong></span>
                      <span>Photos: <strong style={{ color: 'var(--text-primary)' }}>{product.product_photos_qty || 0}</strong></span>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <div className="theme-card overflow-hidden">
              <div className="overflow-x-auto">
                <table className="min-w-full">
                  <thead style={{ background: 'var(--bg-secondary)', borderBottom: '1px solid var(--border-color)' }}>
                    <tr>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Product</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Category</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Weight (g)</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>Photos</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.items.map((product) => (
                      <tr
                        key={product.product_id}
                        className="transition-colors hover:bg-gray-50"
                        style={{ borderBottom: '1px solid var(--border-color)' }}
                      >
                        <td className="px-4 py-3 whitespace-nowrap">
                          <Link
                            to={`/products/${product.product_id}`}
                            className="flex items-center gap-3 group"
                          >
                            <ProductImage
                              category={product.product_category_name}
                              className="w-14 h-10 shrink-0"
                              rounded="rounded-lg"
                            />
                            <span className="text-sm font-mono font-medium" style={{ color: 'var(--accent-primary)' }}>
                              {product.product_id.substring(0, 12)}...
                            </span>
                          </Link>
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm" style={{ color: 'var(--text-secondary)' }}>
                          {formatCategoryLabel(product.product_category_name)}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm" style={{ color: 'var(--text-secondary)' }}>
                          {formatNumber(product.product_weight_g)}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap text-sm" style={{ color: 'var(--text-secondary)' }}>
                          {product.product_photos_qty || 0}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="theme-card px-5 py-3 flex flex-col sm:flex-row items-center justify-between gap-3">
            <div className="text-sm" style={{ color: 'var(--text-secondary)' }}>
              Showing <strong style={{ color: 'var(--text-primary)' }}>{(page - 1) * pageSize + 1}</strong> to{' '}
              <strong style={{ color: 'var(--text-primary)' }}>{Math.min(page * pageSize, data.total)}</strong> of{' '}
              <strong style={{ color: 'var(--text-primary)' }}>{formatNumber(data.total)}</strong> products
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
                className="theme-btn-secondary px-3 py-1.5 text-sm disabled:opacity-50"
              >
                Previous
              </button>
              <button
                onClick={() => setPage((p) => p + 1)}
                disabled={page * pageSize >= data.total}
                className="theme-btn-secondary px-3 py-1.5 text-sm disabled:opacity-50"
              >
                Next
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  )
}

export default Products
