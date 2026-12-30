import React, { useState, useEffect, useMemo } from 'react'
import { Package } from 'lucide-react'
import { DEFAULT_PRODUCT_IMAGE, getProductImageInfo } from '../utils/productImages'

export default function ProductImage({
  category,
  verifiedUrl = null,
  alt,
  className = '',
  showLabel = false,
  labelText,
  rounded = 'rounded-xl',
}) {
  const info = useMemo(() => getProductImageInfo(category, verifiedUrl), [category, verifiedUrl])

  // Build deduplicated fallback chain: primary (JPG) -> category SVG -> default SVG
  const candidates = useMemo(() => {
    const list = [info.src, info.fallbackSrc, DEFAULT_PRODUCT_IMAGE].filter(Boolean)
    return [...new Set(list)]
  }, [info.src, info.fallbackSrc])

  const [attempt, setAttempt] = useState(0)
  const [loaded, setLoaded] = useState(false)

  useEffect(() => {
    setAttempt(0)
    setLoaded(false)
  }, [candidates])

  const hardFailed = attempt >= candidates.length
  const activeSrc = hardFailed ? null : candidates[attempt]

  const handleError = () => {
    setAttempt((prev) => prev + 1)
    setLoaded(false)
  }

  const badgeText = labelText || info.disclaimer

  return (
    <div
      className={`relative overflow-hidden select-none ${rounded} ${className}`}
      style={{
        background: 'var(--bg-secondary)',
        border: '1px solid var(--border-color)',
      }}
    >
      {!loaded && !hardFailed && (
        <div className="absolute inset-0 theme-skeleton" aria-hidden="true" />
      )}

      {hardFailed ? (
        <div
          className="w-full h-full flex flex-col items-center justify-center gap-1 p-2"
          style={{ color: 'var(--text-muted)' }}
          role="img"
          aria-label={alt || info.alt}
        >
          <Package className="w-7 h-7 opacity-70" />
          <span className="text-[10px] font-medium truncate max-w-full">{info.label}</span>
        </div>
      ) : (
        <img
          src={activeSrc}
          alt={alt || info.alt}
          loading="lazy"
          decoding="async"
          onLoad={() => setLoaded(true)}
          onError={handleError}
          className={`w-full h-full object-cover transition-all duration-300 ${
            loaded ? 'opacity-100 scale-100' : 'opacity-0 scale-105'
          } group-hover:scale-105`}
        />
      )}

      {showLabel && info.isRepresentative && badgeText && (
        <span
          className="absolute bottom-2 left-2 px-2 py-0.5 rounded-full text-[10px] font-medium backdrop-blur-md"
          style={{
            background: 'rgba(2, 6, 23, 0.72)',
            color: '#f1f5f9',
            border: '1px solid rgba(255, 255, 255, 0.16)',
          }}
          title="Representative category image (Olist dataset does not include verified SKU photos)"
        >
          {badgeText}
        </span>
      )}
    </div>
  )
}
