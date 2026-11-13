import { useEffect, useState } from 'react'

// A small hash router: "#/workspace/benchmark" gives ["workspace", "benchmark"].
const parts = () => window.location.hash.replace(/^#\/?/, '').split('/').filter(Boolean)

export function useRoute() {
  const [route, setRoute] = useState<string[]>(parts)
  useEffect(() => {
    const on = () => setRoute(parts())
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return route
}

export const go = (path: string) => {
  window.location.hash = path.startsWith('#') ? path : `#/${path.replace(/^\//, '')}`
}

// Screens that these examples do not rebuild open in the current console.
export const consoleLink = (hash: string) => `/console.html?gate=none#/${hash}`
