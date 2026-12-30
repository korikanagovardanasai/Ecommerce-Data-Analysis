import React, { useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Info } from 'lucide-react'
import { productsAPI } from '../services/api'
import useApi from '../hooks/useApi'
import { formatCurrency, formatNumber } from '../utils/formatters'
import { formatCategoryLabel } from '../utils/productImages'
import { ProductImage, Badge, LoadingSkeleton, ErrorState } from '../components'

const ProductDetail = () => {
  const { productId } = useParams()
  const navigate = useNavigate()
  const { data: rawProduct, loading, error, execute } = useApi(productsAPI.getById, null, false)

  useEffect(() => {
    if (productId) {
      execute(productId).catch(() => {})
    }
  }, [productId, execute])

  const product = rawProduct ? {
    ...(rawProduct.product || rawProduct),
    stats: rawProduct.popularity ? {
      total_orders: rawProduct.popularity.total_orders ?? rawProduct.popularity.total_purchases ?? 0,
      revenue: rawProduct.popularity.total_revenue ?? 0,
      avg_price: rawProduct.popularity.average_price ?? (
        (rawProduct.popularity.total_purchases ?? 0) > 0
          ? (rawProduct.popularity.total_revenue ?? 0) / rawProduct.popularity.total_purchases
          : 0
      ),
      avg_review: rawProduct.popularity.average_review_score ?? null,
      rank: rawProduct.popularity.popularity_rank ?? null,
    } : null,
    category_english: rawProduct.category_english,
  } : null

  if (loading) {
    return <div className="p-6"><LoadingSkeleton variant="card" count={2} /></div>
  }

  if (error || !product) {
    return (
      <div className="container mx-auto px-4 py-6 space-y-4">
        <button
          onClick={() => navigate(-1)}
          className="inline-flex items-center gap-1.5 text-sm font-medium"
          style={{ color: 'var(--accent-primary)' }}
        >
          <ArrowLeft className="w-4 h-4" />
          Back
        </button>
        <ErrorState message="Product not found or failed to load." onRetry={() => execute(productId)} />
      </div>
    )
  }

  const displayCategory = product.category_english || product.product_category_name

  return (
    <div className="container mx-auto px-2 sm:px-4 py-4 space-y-6">
      <button
        onClick={() => navigate(-1)}
        className="inline-flex items-center gap-1.5 text-sm font-medium transition-opacity hover:opacity-80"
        style={{ color: 'var(--accent-primary)' }}
      >
        <ArrowLeft className="w-4 h-4" />
        Back to Products
      </button>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Representative Category Image Card */}
        <div className="theme-card-3d p-4 flex flex-col gap-3">
          <ProductImage
            category={displayCategory}
            className="w-full aspect-[4/3]"
            showLabel
            labelText="Representative category image"
          />
          <p className="text-xs flex items-start gap-1.5 px-1" style={{ color: 'var(--text-muted)' }}>
            <Info className="w-3.5 h-3.5 shrink-0 mt-0.5" />
            <span>
              Shown as a representative category image for <strong style={{ color: 'var(--text-secondary)' }}>{formatCategoryLabel(displayCategory)}</strong>. The Olist dataset does not include verified product photographs.
            </span>
          </p>
        </div>

        {/* Product Metadata */}
        <div className="theme-card-3d p-6 space-y-4">
          <div className="flex items-start justify-between gap-3 pb-3" style={{ borderBottom: '1px solid var(--border-color)' }}>
            <h2 className="text-xl font-bold" style={{ color: 'var(--text-primary)' }}>Product Info</h2>
            <Badge variant="primary">{formatCategoryLabel(displayCategory)}</Badge>
          </div>
          <div className="space-y-3 text-sm">
            <div>
              <span className="font-semibold" style={{ color: 'var(--text-muted)' }}>ID:</span>
              <span className="ml-2 font-mono break-all" style={{ color: 'var(--text-primary)' }}>{product.product_id}</span>
            </div>
            <div>
              <span className="font-semibold" style={{ color: 'var(--text-muted)' }}>Category:</span>
              <span className="ml-2" style={{ color: 'var(--text-primary)' }}>{displayCategory || 'N/A'}</span>
            </div>
            <div>
              <span className="font-semibold" style={{ color: 'var(--text-muted)' }}>Weight:</span>
              <span className="ml-2" style={{ color: 'var(--text-primary)' }}>{formatNumber(product.product_weight_g)} g</span>
            </div>
            <div>
              <span className="font-semibold" style={{ color: 'var(--text-muted)' }}>Dimensions (LxWxH):</span>
              <span className="ml-2" style={{ color: 'var(--text-primary)' }}>
                {product.product_length_cm || '-'} x {product.product_width_cm || '-'} x {product.product_height_cm || '-'} cm
              </span>
            </div>
            <div>
              <span className="font-semibold" style={{ color: 'var(--text-muted)' }}>Photos Qty (Olist metadata):</span>
              <span className="ml-2" style={{ color: 'var(--text-primary)' }}>{product.product_photos_qty || 0}</span>
            </div>
          </div>
        </div>

        {/* Popularity Stats */}
        <div className="theme-card-3d p-6 space-y-4">
          <h2 className="text-xl font-bold pb-3" style={{ color: 'var(--text-primary)', borderBottom: '1px solid var(--border-color)' }}>
            Popularity Stats
          </h2>
          {product.stats ? (
            <div className="space-y-3 text-sm">
              <div className="flex justify-between">
                <span className="font-semibold" style={{ color: 'var(--text-muted)' }}>Total Orders</span>
                <span className="font-bold" style={{ color: 'var(--text-primary)' }}>{formatNumber(product.stats.total_orders)}</span>
              </div>
              <div className="flex justify-between">
                <span className="font-semibold" style={{ color: 'var(--text-muted)' }}>Total Revenue</span>
                <span className="font-bold" style={{ color: 'var(--text-primary)' }}>{formatCurrency(product.stats.revenue)}</span>
              </div>
              <div className="flex justify-between">
                <span className="font-semibold" style={{ color: 'var(--text-muted)' }}>Average Price</span>
                <span className="font-bold" style={{ color: 'var(--text-primary)' }}>{formatCurrency(product.stats.avg_price)}</span>
              </div>
              <div className="flex justify-between">
                <span className="font-semibold" style={{ color: 'var(--text-muted)' }}>Average Review</span>
                <span className="font-semibold" style={{ color: 'var(--warning)' }}>
                  {product.stats.avg_review?.toFixed(1) || 'N/A'} ★
                </span>
              </div>
              {product.stats.rank && (
                <div className="flex justify-between">
                  <span className="font-semibold" style={{ color: 'var(--text-muted)' }}>Category Rank</span>
                  <span className="font-bold" style={{ color: 'var(--accent-primary)' }}>#{product.stats.rank}</span>
                </div>
              )}
            </div>
          ) : (
            <div className="text-sm italic" style={{ color: 'var(--text-muted)' }}>Stats not available for this product.</div>
          )}
        </div>
      </div>
    </div>
  )
}

export default ProductDetail
