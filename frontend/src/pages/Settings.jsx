import React, { useMemo, useState } from 'react'
import { Palette, RotateCcw, Sparkles, Moon, Sun } from 'lucide-react'
import { systemAPI, agentAPI } from '../services/api'
import useApi from '../hooks/useApi'
import { useTheme } from '../themes/ThemeContext'
import { applyThemeToDocument } from '../themes/themes'
import { ThemePreviewCard } from '../components'

const ANIMATION_OPTIONS = [
  { id: 'off', label: 'Off', desc: 'Instant switches' },
  { id: 'subtle', label: 'Subtle', desc: 'Light motion' },
  { id: 'normal', label: 'Normal', desc: 'Full 3D hover' },
]

const Settings = () => {
  const { data: health, loading } = useApi(systemAPI.check)
  const { data: agentStatus, loading: agentLoading } = useApi(agentAPI.getStatus)
  const {
    themeId,
    theme,
    themes,
    setTheme,
    resetTheme,
    animationIntensity,
    setAnimationIntensity,
  } = useTheme()
  const [filter, setFilter] = useState('all')

  const filteredThemes = useMemo(() => {
    if (filter === 'all') return themes
    return themes.filter((t) => t.mode === filter)
  }, [themes, filter])

  const StatusBadge = ({ status }) => {
    const isOk = status === 'ok' || status === 'healthy' || status === 'connected' || status === true
    return (
      <span
        className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border"
        style={
          isOk
            ? { background: 'rgba(16,185,129,0.14)', color: 'var(--success)', borderColor: 'rgba(16,185,129,0.3)' }
            : { background: 'rgba(239,68,68,0.14)', color: 'var(--danger)', borderColor: 'rgba(239,68,68,0.3)' }
        }
      >
        {isOk ? 'Operational' : 'Issue'}
      </span>
    )
  }

  return (
    <div className="container mx-auto px-4 py-6 space-y-6">
      <div>
        <h1 className="text-2xl font-bold" style={{ color: 'var(--text-primary)' }}>Settings</h1>
        <p className="text-sm mt-1" style={{ color: 'var(--text-muted)' }}>
          Appearance personalization, system configuration, and live service status
        </p>
      </div>

      {/* Appearance & Personalization */}
      <section className="theme-card-3d p-6 space-y-6">
        <div
          className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-4"
          style={{ borderBottom: '1px solid var(--border-color)' }}
        >
          <div className="flex items-center gap-3">
            <div
              className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
              style={{
                background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
                color: 'var(--text-on-accent)',
                boxShadow: '0 6px 18px -6px var(--accent-glow)',
              }}
            >
              <Palette className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold" style={{ color: 'var(--text-primary)' }}>
                Appearance &amp; Personalization
              </h2>
              <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
                Customize your dashboard with {themes.length} curated 3D themes and motion controls
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={resetTheme}
            className="theme-btn-secondary inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold self-start sm:self-auto"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Reset to Default
          </button>
        </div>

        {/* Current theme + Animation intensity */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div
            className="rounded-xl p-4 flex items-center justify-between gap-4"
            style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)' }}
          >
            <div className="flex items-center gap-3 min-w-0">
              <div
                className="w-12 h-12 rounded-xl shrink-0"
                style={{
                  background: `linear-gradient(135deg, ${theme.preview[0]}, ${theme.preview[2]}, ${theme.preview[3]})`,
                  boxShadow: '0 8px 20px -8px var(--accent-glow)',
                  border: '1px solid var(--border-strong)',
                }}
              />
              <div className="min-w-0">
                <p className="text-[11px] uppercase tracking-wider font-semibold" style={{ color: 'var(--text-muted)' }}>
                  Current Theme
                </p>
                <p className="text-base font-bold truncate" style={{ color: 'var(--text-primary)' }}>
                  {theme.name}
                </p>
                <p className="text-xs truncate" style={{ color: 'var(--text-secondary)' }}>
                  {theme.subtitle}
                </p>
              </div>
            </div>
            <span
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium shrink-0"
              style={{ background: 'var(--accent-soft)', color: 'var(--accent-primary)' }}
            >
              {theme.mode === 'dark' ? <Moon className="w-3 h-3" /> : <Sun className="w-3 h-3" />}
              {theme.mode === 'dark' ? 'Dark' : 'Light'}
            </span>
          </div>

          <div
            className="rounded-xl p-4 flex flex-col justify-between gap-3"
            style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)' }}
          >
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4" style={{ color: 'var(--accent-primary)' }} />
              <span className="text-xs uppercase tracking-wider font-semibold" style={{ color: 'var(--text-muted)' }}>
                Animation Intensity
              </span>
            </div>
            <div className="grid grid-cols-3 gap-2">
              {ANIMATION_OPTIONS.map((opt) => {
                const active = animationIntensity === opt.id
                return (
                  <button
                    key={opt.id}
                    type="button"
                    aria-pressed={active}
                    onClick={() => setAnimationIntensity(opt.id)}
                    className="rounded-lg px-3 py-2 text-center transition-all focus:outline-none focus-visible:ring-2"
                    style={
                      active
                        ? {
                            background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
                            color: 'var(--text-on-accent)',
                            boxShadow: '0 6px 16px -6px var(--accent-glow)',
                          }
                        : {
                            background: 'var(--surface)',
                            color: 'var(--text-secondary)',
                            border: '1px solid var(--border-color)',
                          }
                    }
                  >
                    <div className="text-xs font-bold">{opt.label}</div>
                    <div className="text-[10px] opacity-80">{opt.desc}</div>
                  </button>
                )
              })}
            </div>
          </div>
        </div>

        {/* Filter pills */}
        <div className="flex flex-wrap items-center justify-between gap-3">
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
          <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
            Respects your system reduced-motion setting automatically.
          </p>
        </div>

        {/* 20 Theme preview cards */}
        <div
          className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-5 gap-3.5"
          onMouseLeave={() => applyThemeToDocument(themeId, animationIntensity)}
        >
          {filteredThemes.map((item) => (
            <ThemePreviewCard
              key={item.id}
              theme={item}
              isSelected={item.id === themeId}
              onSelect={setTheme}
              onHover={(id) => applyThemeToDocument(id, animationIntensity)}
              onLeave={() => applyThemeToDocument(themeId, animationIntensity)}
            />
          ))}
        </div>
      </section>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* System Status */}
        <div className="theme-card-3d p-6">
          <h2 className="text-lg font-bold mb-4 pb-2" style={{ color: 'var(--text-primary)', borderBottom: '1px solid var(--border-color)' }}>
            System Status
          </h2>

          {loading ? (
            <div style={{ color: 'var(--text-muted)' }}>Checking system health...</div>
          ) : (
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <span className="font-medium" style={{ color: 'var(--text-secondary)' }}>API Server</span>
                <StatusBadge status={health?.status} />
              </div>
              <div className="flex justify-between items-center">
                <span className="font-medium" style={{ color: 'var(--text-secondary)' }}>Database Connection</span>
                <StatusBadge status={health?.database} />
              </div>

              <div className="pt-4 mt-2" style={{ borderTop: '1px solid var(--border-color)' }}>
                <h3 className="text-xs font-semibold uppercase tracking-wider mb-3" style={{ color: 'var(--text-muted)' }}>
                  ML Models
                </h3>
                <div className="space-y-3 pl-2">
                  <div className="flex justify-between items-center">
                    <span style={{ color: 'var(--text-secondary)' }}>Segmentation Model</span>
                    <StatusBadge status={health?.ml_models?.segmentation} />
                  </div>
                  <div className="flex justify-between items-center">
                    <span style={{ color: 'var(--text-secondary)' }}>Prediction Model</span>
                    <StatusBadge status={health?.ml_models?.prediction} />
                  </div>
                  <div className="flex justify-between items-center">
                    <span style={{ color: 'var(--text-secondary)' }}>Recommendation Engine</span>
                    <StatusBadge status={health?.ml_models?.recommendation} />
                  </div>
                </div>
              </div>

              <div className="pt-4 mt-2" style={{ borderTop: '1px solid var(--border-color)' }}>
                <h3 className="text-xs font-semibold uppercase tracking-wider mb-3" style={{ color: 'var(--text-muted)' }}>
                  AI Agent
                </h3>
                {agentLoading ? (
                  <div className="text-sm pl-2" style={{ color: 'var(--text-muted)' }}>Checking AI agent status...</div>
                ) : agentStatus ? (
                  <div className="space-y-2 pl-2 text-sm">
                    <div className="flex justify-between items-center">
                      <span style={{ color: 'var(--text-secondary)' }}>Chat Assistant ({agentStatus.mode})</span>
                      <StatusBadge status={agentStatus.available} />
                    </div>
                    <div className="flex justify-between items-center text-xs" style={{ color: 'var(--text-muted)' }}>
                      <span>Model</span>
                      <span>{agentStatus.model}</span>
                    </div>
                    {agentStatus.blocked_component && (
                      <div
                        className="text-xs rounded-lg p-2 border"
                        style={{ background: 'rgba(245,158,11,0.12)', color: 'var(--warning)', borderColor: 'rgba(245,158,11,0.3)' }}
                      >
                        Windows policy blocked <span className="font-mono">{agentStatus.blocked_component}</span>.
                        {agentStatus.mode === 'gemini_rest' ? ' Using official Gemini HTTPS REST API.' : ''}
                      </div>
                    )}
                    {!agentStatus.available && agentStatus.reason && (
                      <div
                        className="text-xs rounded-lg p-2 border"
                        style={{ background: 'rgba(239,68,68,0.12)', color: 'var(--danger)', borderColor: 'rgba(239,68,68,0.3)' }}
                      >
                        {agentStatus.reason}
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="text-sm pl-2" style={{ color: 'var(--text-muted)' }}>Unable to fetch AI agent status.</div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* About */}
        <div className="theme-card-3d p-6">
          <h2 className="text-lg font-bold mb-4 pb-2" style={{ color: 'var(--text-primary)', borderBottom: '1px solid var(--border-color)' }}>
            About Platform
          </h2>
          <div className="space-y-3 text-sm" style={{ color: 'var(--text-secondary)' }}>
            <div className="flex justify-between">
              <span className="font-semibold" style={{ color: 'var(--text-primary)' }}>Platform Version:</span>
              <span>1.0.0</span>
            </div>
            <div className="flex justify-between">
              <span className="font-semibold" style={{ color: 'var(--text-primary)' }}>Dataset:</span>
              <span>Olist Brazilian E-Commerce</span>
            </div>
            <div className="flex justify-between">
              <span className="font-semibold" style={{ color: 'var(--text-primary)' }}>Frontend Stack:</span>
              <span>React, Tailwind CSS, Recharts</span>
            </div>
            <div className="flex justify-between">
              <span className="font-semibold" style={{ color: 'var(--text-primary)' }}>Backend Stack:</span>
              <span>FastAPI, SQLAlchemy, Scikit-learn</span>
            </div>
          </div>
        </div>

        {/* Data Pipeline */}
        <div className="theme-card-3d p-6 md:col-span-2">
          <h2 className="text-lg font-bold mb-4 pb-2" style={{ color: 'var(--text-primary)', borderBottom: '1px solid var(--border-color)' }}>
            Data Pipeline
          </h2>
          <p className="text-sm mb-4" style={{ color: 'var(--text-secondary)' }}>
            If the system is missing data or models are offline, run the following pipeline scripts from the project root directory to initialize the system:
          </p>

          <div
            className="rounded-xl p-4 font-mono text-sm overflow-x-auto"
            style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', color: 'var(--success)' }}
          >
            <div className="mb-2" style={{ color: 'var(--text-muted)' }}># 1. Load CSV data into database</div>
            <div>python -m scripts.load_data</div>
            <br />
            <div className="mb-2" style={{ color: 'var(--text-muted)' }}># 2. Clean and preprocess features</div>
            <div>python -m scripts.preprocess</div>
            <br />
            <div className="mb-2" style={{ color: 'var(--text-muted)' }}># 3. Train ML Models</div>
            <div>python -m scripts.train_segmentation</div>
            <div>python -m scripts.train_prediction</div>
            <div>python -m scripts.build_recommendations</div>
            <div>python -m scripts.run_nlp</div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Settings
