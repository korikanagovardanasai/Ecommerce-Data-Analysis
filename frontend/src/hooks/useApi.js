import { useState, useEffect, useCallback, useRef } from 'react'

export function useApi(apiFunc, params = null, autoFetch = true) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(autoFetch)
  const [error, setError] = useState(null)

  const apiFuncRef = useRef(apiFunc)
  const mountedRef = useRef(true)

  useEffect(() => {
    apiFuncRef.current = apiFunc
  })

  useEffect(() => {
    mountedRef.current = true
    return () => {
      mountedRef.current = false
    }
  }, [])

  // Keep execute referentially stable so consumers using inline functions
  // with useEffect([execute]) never trigger infinite re-render/request loops.
  const execute = useCallback(async (...args) => {
    if (mountedRef.current) {
      setLoading(true)
      setError(null)
    }
    try {
      const result = await apiFuncRef.current(...args)
      if (mountedRef.current) {
        setData(result)
      }
      return result
    } catch (err) {
      if (mountedRef.current) {
        const errorMsg = err.response?.data?.detail || err.message || 'An error occurred'
        setError(errorMsg)
      }
      throw err
    } finally {
      if (mountedRef.current) {
        setLoading(false)
      }
    }
  }, [])

  useEffect(() => {
    if (autoFetch) {
      const promise = (params !== null && params !== undefined)
        ? execute(params)
        : execute()
      promise.catch(() => {})
    }
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  return { data, loading, error, execute, setData }
}

export default useApi
