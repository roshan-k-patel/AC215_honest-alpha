import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export const n0 = (n: number | null | undefined) => (n == null || Number.isNaN(n) ? '—' : Math.round(n).toLocaleString('en-US'))
export const fix2 = (n: number | null | undefined) => (n == null || Number.isNaN(n) ? '—' : n.toFixed(2))
export const pct = (k: number, n: number) => (n ? `${Math.round((100 * k) / n)}%` : '—')

export function when(iso?: string | null) {
  if (!iso) return '—'
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString('en-GB', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
}

// "anthropic/claude-opus-5-5" reads as "Opus 5.5"
export function modelName(m?: string | null) {
  const x = String(m || 'unknown').replace(/^anthropic\//, '')
  const c = x.match(/^claude-([a-z]+)-(\d+)-(\d+)$/)
  return c ? `${c[1][0].toUpperCase()}${c[1].slice(1)} ${c[2]}.${c[3]}` : x
}
