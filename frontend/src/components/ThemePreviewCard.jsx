import React from 'react'
import { Check, Moon, Sun } from 'lucide-react'

export default function ThemePreviewCard({
  theme,
  isSelected,
  onSelect,
  onHover,
  onLeave,
  compact = false,
}) {
  const [bg, surface, accent1, accent2, accent3] = theme.preview

  return (
    <button
      type="button"
      onClick={() => onSelect(theme.id)}
      onMouseEnter={onHover ? () => onHover(theme.id) : undefined}
      onMouseLeave={onLeave}
      aria-pressed={isSelected}
      aria-label={`Select ${theme.name} theme (${theme.mode}, ${theme.subtitle})`}
      className="group relative w-full text-left rounded-xl overflow-hidden focus:outline-none focus-visible:ring-2 transition-all duration-200"
      style={{
        background: 'var(--surface)',
        border: isSelected
          ? `2px solid var(--accent-primary)`
          : '1px solid var(--border-color)',
        boxShadow: isSelected
          ? `0 0 0 3px var(--accent-soft), 0 10px 24px -8px var(--accent-glow)`
          : `0 6px 18px -10px var(--shadow-color)`,
        '--tw-ring-color': 'var(--accent-primary)',
      }}
    >
      {/* Mini futuristic 3D UI preview */}
      <div
        className={`relative w-full overflow-hidden ${compact ? 'h-16' : 'h-20'} p-2 flex gap-1.5`}
        style={{ background: bg }}
      >
        {/* Subtle radial glow */}
        <div
          className="absolute -top-4 -right-4 w-16 h-16 rounded-full opacity-55 blur-xl pointer-events-none"
          style={{ background: accent1 }}
        />
        {/* Mini sidebar */}
        <div
          className="w-5 h-full rounded-md flex flex-col gap-1 p-1 shrink-0"
          style={{ background: surface, border: `1px solid ${accent1}33` }}
        >
          <div className="w-full h-1.5 rounded-full" style={{ background: accent1 }} />
          <div className="w-full h-1 rounded-full opacity-40" style={{ background: accent2 }} />
          <div className="w-full h-1 rounded-full opacity-25" style={{ background: accent3 }} />
        </div>
        {/* Mini dashboard content */}
        <div className="flex-1 flex flex-col gap-1.5 min-w-0">
          <div className="flex gap-1">
            <div className="flex-1 h-4 rounded" style={{ background: surface, border: `1px solid ${accent1}2a` }} />
            <div className="flex-1 h-4 rounded" style={{ background: surface, border: `1px solid ${accent2}2a` }} />
          </div>
          <div
            className="flex-1 rounded px-1.5 py-1 flex items-end gap-1"
            style={{ background: surface, border: `1px solid ${accent1}24` }}
          >
            <span className="flex-1 h-[40%] rounded-sm" style={{ background: accent1 }} />
            <span className="flex-1 h-[75%] rounded-sm" style={{ background: accent2 }} />
            <span className="flex-1 h-[55%] rounded-sm" style={{ background: accent3 }} />
            <span className="flex-1 h-[92%] rounded-sm" style={{ background: accent1 }} />
            <span className="flex-1 h-[68%] rounded-sm" style={{ background: accent2 }} />
          </div>
        </div>

        {/* Active indicator badge */}
        {isSelected && (
          <div
            className="absolute top-1.5 right-1.5 w-5 h-5 rounded-full flex items-center justify-center shadow-md"
            style={{
              background: `linear-gradient(135deg, ${accent1}, ${accent2})`,
              color: theme.mode === 'light' ? '#ffffff' : theme.vars['--text-on-accent'],
            }}
          >
            <Check className="w-3 h-3 stroke-[3]" />
          </div>
        )}
      </div>

      {/* Label & color swatches */}
      <div className="p-2.5 flex items-center justify-between gap-2">
        <div className="min-w-0">
          <p
            className="text-xs font-semibold truncate"
            style={{ color: 'var(--text-primary)' }}
          >
            {theme.name}
          </p>
          <p
            className="text-[11px] truncate"
            style={{ color: 'var(--text-muted)' }}
          >
            {theme.subtitle}
          </p>
        </div>

        <div className="flex flex-col items-end gap-1 shrink-0">
          <span
            className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded-full text-[10px] font-medium"
            style={{
              background: 'var(--accent-soft)',
              color: 'var(--text-secondary)',
            }}
          >
            {theme.mode === 'dark' ? <Moon className="w-2.5 h-2.5" /> : <Sun className="w-2.5 h-2.5" />}
            {theme.mode === 'dark' ? 'Dark' : 'Light'}
          </span>
          <div className="flex items-center -space-x-1">
            {[accent1, accent2, accent3].map((swatch, idx) => (
              <span
                key={idx}
                className="w-2.5 h-2.5 rounded-full ring-1 ring-black/20"
                style={{ backgroundColor: swatch }}
              />
            ))}
          </div>
        </div>
      </div>
    </button>
  )
}
