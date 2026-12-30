import React, { createContext, useContext, useState, useEffect, useCallback, useMemo } from 'react'
import {
  THEMES,
  DEFAULT_THEME_ID,
  THEME_STORAGE_KEY,
  ANIMATION_STORAGE_KEY,
  VALID_ANIMATIONS,
  getThemeById,
  getStoredThemeId,
  getStoredAnimationIntensity,
  applyThemeToDocument,
} from './themes.js'

const ThemeContext = createContext(null)

export function ThemeProvider({ children }) {
  const [themeId, setThemeId] = useState(() => getStoredThemeId())
  const [animationIntensity, setAnimationState] = useState(() => getStoredAnimationIntensity())

  useEffect(() => {
    applyThemeToDocument(themeId, animationIntensity)
  }, [themeId, animationIntensity])

  const setTheme = useCallback((nextId) => {
    const safe = getThemeById(nextId).id
    setThemeId(safe)
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, safe)
    } catch {
      // Ignore storage quota/privacy mode errors
    }
  }, [])

  const resetTheme = useCallback(() => {
    setTheme(DEFAULT_THEME_ID)
  }, [setTheme])

  const setAnimationIntensity = useCallback((next) => {
    const safe = VALID_ANIMATIONS.includes(next) ? next : 'normal'
    setAnimationState(safe)
    try {
      window.localStorage.setItem(ANIMATION_STORAGE_KEY, safe)
    } catch {
      // Ignore storage errors
    }
  }, [])

  const theme = useMemo(() => getThemeById(themeId), [themeId])

  const value = useMemo(
    () => ({
      themeId: theme.id,
      theme,
      themes: THEMES,
      setTheme,
      resetTheme,
      animationIntensity,
      setAnimationIntensity,
      chartColors: theme.chartColors,
    }),
    [theme, setTheme, resetTheme, animationIntensity, setAnimationIntensity]
  )

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}

export function useTheme() {
  const ctx = useContext(ThemeContext)
  if (!ctx) {
    throw new Error('useTheme must be used inside ThemeProvider')
  }
  return ctx
}

export function useChartTheme() {
  const { theme } = useTheme()
  return useMemo(
    () => ({
      colors: theme.chartColors,
      grid: theme.vars['--chart-grid'],
      axis: theme.vars['--chart-axis'],
      tooltipStyle: {
        backgroundColor: theme.vars['--tooltip-bg'],
        borderColor: theme.vars['--border-strong'],
        borderRadius: '12px',
        color: theme.vars['--text-primary'],
        boxShadow: `0 12px 28px ${theme.vars['--shadow-color']}`,
        fontSize: '12px',
      },
      tooltipItemStyle: {
        color: theme.vars['--text-primary'],
      },
      tooltipLabelStyle: {
        color: theme.vars['--text-secondary'],
        fontWeight: 600,
        marginBottom: '4px',
      },
    }),
    [theme]
  )
}
