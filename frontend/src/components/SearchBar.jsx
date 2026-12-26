import { useState, useEffect } from 'react'
import { Search } from 'lucide-react'

export default function SearchBar({ value, onChange, onSearch, placeholder = "Search...", className = "", debounceMs = 300 }) {
  const [localValue, setLocalValue] = useState(value ?? '')

  useEffect(() => {
    if (value !== undefined) setLocalValue(value)
  }, [value])

  useEffect(() => {
    if (!onSearch) return
    const timer = setTimeout(() => {
      onSearch(localValue)
    }, debounceMs)
    return () => clearTimeout(timer)
  }, [localValue, debounceMs]) // eslint-disable-line react-hooks/exhaustive-deps

  const handleChange = (e) => {
    setLocalValue(e.target.value)
    if (onChange) onChange(e)
  }

  return (
    <div className={`relative ${className}`}>
      <div className="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none">
        <Search className="w-4 h-4 text-gray-400" />
      </div>
      <input
        type="text"
        value={localValue}
        onChange={handleChange}
        className="block w-full py-2 pl-10 pr-3 text-sm border border-gray-300 rounded-lg bg-white focus:ring-primary-500 focus:border-primary-500 placeholder-gray-400 shadow-sm"
        placeholder={placeholder}
      />
    </div>
  )
}
