import React, { useState, useEffect, useRef, useMemo, useCallback } from 'react'
import { Palette, X, RotateCcw, Sparkles } from 'lucide-react'
import { useTheme } from '../themes/ThemeContext'
import { applyThemeToDocument } from '../themes/themes'
import ThemePreviewCard from './ThemePreviewCard'

export default function ThemeSwitcher() {
  const { themeId, theme, themes, setTheme, resetTheme, animationIntensity } = useTheme()
  const [open, setOpen] = useState(false)
  const [filter, setFilter] = useState('all')
  const triggerRef = useRef(null)
  const panelRef = useRef(null)
  const closeBtnRef = useRef(null)

  const filteredThemes = useMemo(() => {
    if (filter === 'all') return themes
    return themes.filter((t) => t.mode === filter)
  }, [themes, filter])

  const closePanel = useCallback(() => {
    applyThemeToDocument(themeId, animationIntensity)
    setOpen(false)
    triggerRef.current?.focus()
  }, [themeId, animationIntensity])

  useEffect(() => {
    if (!open) return
    closeBtnRef.current?.focus()

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        closePanel()
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('keydown', handleKeyDown)
    }
  }, [open, closePanel])

  const handleSelect = useCallback((id) => {
    setTheme(id)
  }, [setTheme])

  const handlePreviewHover = useCallback((id) => {
    applyThemeToDocument(id, animationIntensity)
  }, [animationIntensity])

  const handlePreviewLeave = useCallback(() => {
    applyThemeToDocument(themeId, animationIntensity)
  }, [themeId, animationIntensity])

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-label="Open theme customization panel"
        title={`Theme: ${theme.name}`}
        className="relative inline-flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-medium focus:outline-none focus-visible:ring-2 transition-all duration-200"
        style={{
          background: 'var(--surface)',
          color: 'var(--text-primary)',
          border: '1px solid var(--border-color)',
          boxShadow: '0 4px 16px -6px var(--accent-glow)',
        }}
      >
        <Palette className="w-4 h-4" style={{ color: 'var(--accent-primary)' }} />
        <span className="hidden md:inline max-w-[120px] truncate">{theme.name}</span>
        <span
          className="w-2.5 h-2.5 rounded-full shrink-0"
          style={{
            background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
            boxShadow: '0 0 8px var(--accent-glow)',
          }}
        />
      </button>

      {open && (
        <div
          className="fixed inset-0 z-[70] flex items-end sm:items-center justify-center p-0 sm:p-4"
          style={{ background: 'rgba(2, 6, 23, 0.58)', backdropFilter: 'blur(6px)' }}
          onClick={closePanel}
        >
          <div
            ref={panelRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby="theme-picker-title"
            className="theme-panel theme-panel-enter w-full sm:max-w-4xl max-h-[90vh] sm:max-h-[85vh] flex flex-col overflow-hidden rounded-b-none sm:rounded-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Header */}
            <div
              className="px-5 py-4 flex items-center justify-between gap-4 shrink-0"
              style={{ borderBottom: '1px solid var(--border-color)' }}
            >
              <div className="flex items-center gap-3 min-w-0">
                <div
                  className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
                  style={{
                    background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
                    color: 'var(--text-on-accent)',
                    boxShadow: '0 6px 18px -6px var(--accent-glow)',
                  }}
                >
                  <Sparkles className="w-5 h-5" />
                </div>
                <div className="min-w-0">
                  <h2
                    id="theme-picker-title"
                    className="text-base sm:text-lg font-bold truncate"
                    style={{ color: 'var(--text-primary)' }}
                  >
                    Theme Studio
                  </h2>
                  <p className="text-xs truncate" style={{ color: 'var(--text-muted)' }}>
                    Hover to preview · Click to apply · {themes.length} curated themes
                  </p>
                </div>
              </div>

              <button
                ref={closeBtnRef}
                type="button"
                onClick={closePanel}
                aria-label="Close theme switcher"
                className="p-2 rounded-lg transition-colors focus:outline-none focus-visible:ring-2"
                style={{
                  color: 'var(--text-secondary)',
                  background: 'var(--surface)',
                  border: '1px solid var(--border-color)',
                }}
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Filter tabs */}
            <div
              className="px-5 py-3 flex flex-wrap items-center justify-between gap-3 shrink-0"
              style={{ borderBottom: '1px solid var(--border-color)' }}
            >
              <div className="inline-flex items-center gap-1 p-1 rounded-xl" style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)' }}>
                {[
                  { key: 'all', label: `All (${themes.length})` },
                  { key: 'dark', label: `Dark (${themes.filter((t) => t.mode === 'dark').length})` },
                  { key: 'light', label: `Light (${themes.filter((t) => t.mode === 'light').length})` },
                ].map((tab) => {
                  const active = filter === tab.key
                  return (
                    <button
                      key={tab.key}
                      type="button"
                      onClick={() => setFilter(tab.key)}
                      className="px-3 py-1.5 rounded-lg text-xs font-semibold transition-all"
                      style={
                        active
                          ? {
                              background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
                              color: 'var(--text-on-accent)',
                            }
                          : { color: 'var(--text-secondary)' }
                      }
                    >
                      {tab.label}
                    </button>
                  )
                })}
              </div>

              <span className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                Active: <strong style={{ color: 'var(--accent-primary)' }}>{theme.name}</strong>
              </span>
            </div>

            {/* Responsive 20-theme grid */}
            <div
              className="p-5 overflow-y-auto grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3.5"
              onMouseLeave={handlePreviewLeave}
            >
              {filteredThemes.map((item) => (
                <ThemePreviewCard
                  key={item.id}
                  theme={item}
                  isSelected={item.id === themeId}
                  onSelect={handleSelect}
                  onHover={handlePreviewHover}
                  onLeave={handlePreviewLeave}
                  compact
                />
              ))}
            </div>

            {/* Footer */}
            <div
              className="px-5 py-3 flex flex-wrap items-center justify-between gap-3 shrink-0"
              style={{ borderTop: '1px solid var(--border-color)', background: 'var(--bg-secondary)' }}
            >
              <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
                Saved automatically in your browser. Press <kbd className="px-1.5 py-0.5 rounded text-[10px]" style={{ border: '1px solid var(--border-color)' }}>Esc</kbd> to close.
              </p>
              <button
                type="button"
                onClick={resetTheme}
                className="theme-btn-secondary inline-flex items-center gap-1.5 px-3 py-1.5 text-xs"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                Reset to Default
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
