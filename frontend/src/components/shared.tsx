import { animate, motion, useReducedMotion } from 'motion/react'
import { useEffect, useRef, type ReactNode } from 'react'
import { ArrowUpRight } from 'lucide-react'
import { approachColor, count, type Benchmark, type Count, type Measure, type RecentRun, type Row } from '../lib/api'
import { consoleLink } from '../lib/router'
import { cn, modelName, n0, pct, when } from '../lib/utils'
import { Skeleton, Tip } from './ui/misc'

export function Logo({ size = 26 }: { size?: number }) {
  return <img src="/static/logo.svg" alt="" width={size} height={size} className="block shrink-0 rounded-[6px]" style={{ filter: 'saturate(0.45) brightness(0.95)' }} />
}

// A number that counts up to its value when it first appears and whenever the value changes.
export function CountUp({ value, format = n0, className }: { value: number | null | undefined; format?: (n: number) => string; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null)
  const reduce = useReducedMotion()
  const from = useRef(0)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    if (value == null) { el.textContent = '—'; return }
    if (reduce) { el.textContent = format(value); from.current = value; return }
    const run = animate(from.current, value, { duration: 0.9, ease: [0.2, 0.8, 0.2, 1], onUpdate: (v) => { el.textContent = format(v) } })
    from.current = value
    return () => run.stop()
  }, [value, reduce, format])
  return <span ref={ref} className={cn('num', className)} />
}

export function StatusPill({ ok, loading }: { ok: boolean; loading: boolean }) {
  const text = loading ? 'connecting' : ok ? 'connected' : 'not reachable'
  return (
    <span className="inline-flex items-center gap-2 text-[13px] text-muted-foreground" role="status">
      <span className={cn('h-2 w-2 rounded-full', loading ? 'bg-faint' : ok ? 'bg-ok' : 'bg-bad')} style={ok && !loading ? { animation: 'ha-pulse 2.4s ease-in-out infinite' } : undefined} />
      {text}
    </span>
  )
}

// A fade and a short rise for a screen or a block as it appears.
export function Appear({ children, delay = 0, className }: { children: ReactNode; delay?: number; className?: string }) {
  return (
    <motion.div className={className} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, delay, ease: [0.2, 0.8, 0.2, 1] }}>
      {children}
    </motion.div>
  )
}

// One bar: k of n on a scale that ends at "max" (a share between 0 and 1). The fill grows from zero.
export function Bar({ c, color, max = 1, label, compact }: { c: Count | null; color: string; max?: number; label?: string; compact?: boolean }) {
  if (!c || !c.n) return <div className="num text-[12.5px] text-faint">no such cases</div>
  const share = c.k / c.n
  const width = `${Math.min(100, (100 * share) / max)}%`
  return (
    <Tip text={<span><b className="num">{n0(c.k)} of {n0(c.n)}</b> ({pct(c.k, c.n)}){label ? <><br />{label}</> : null}{c.after != null ? <><br /><span className="text-muted-foreground">After the re-test: <span className="num">{n0(c.after)} of {n0(c.n)}</span></span></> : null}</span>}>
      <div className="flex min-w-0 cursor-default items-center gap-3">
        <div className={cn('relative min-w-0 flex-1 overflow-hidden rounded-[3px] bg-raise', compact ? 'h-2' : 'h-3')}>
          <motion.div className="absolute inset-y-0 left-0 rounded-[3px]" style={{ background: color }} initial={{ width: 0 }} animate={{ width }} transition={{ duration: 0.8, ease: [0.2, 0.8, 0.2, 1] }} />
        </div>
        <div className="num w-[92px] shrink-0 text-right text-[12.5px] text-foreground">
          {n0(c.k)} <span className="text-faint">of</span> {n0(c.n)}
        </div>
        <div className="num w-9 shrink-0 text-right text-[11.5px] text-faint">{pct(c.k, c.n)}</div>
      </div>
    </Tip>
  )
}

// The end of the scale for one measure over a set of rows: the largest share, rounded up to a tenth, and at least 20%.
export function scaleFor(m: Measure, rows: Row[], after: boolean) {
  if (m.type === 'found') return 1
  const top = Math.max(0, ...rows.map((r) => { const c = count(m, r.kinds, after); return c && c.n ? c.k / c.n : 0 }))
  return Math.min(1, Math.max(0.2, Math.ceil(top * 10) / 10))
}

export function ApproachDot({ id }: { id: string }) {
  return <span className="inline-block h-2.5 w-2.5 shrink-0 rounded-[2px]" style={{ background: approachColor(id) }} aria-hidden="true" />
}

// The six latest suite runs. A line opens the suite run in the current console.
export function RunsTable({ runs, loading, error, dense }: { runs: RecentRun[]; loading: boolean; error: string | null; dense?: boolean }) {
  const pad = dense ? 'py-2' : 'py-2.5'
  // the dense table sits in a narrower column, so it leaves out the set of cases
  const cols = dense ? 'grid-cols-[minmax(0,1.5fr)_minmax(0,1.1fr)_84px_124px] max-lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)_84px]' : 'grid-cols-[minmax(0,1.5fr)_minmax(0,1.2fr)_minmax(0,1.2fr)_84px_124px] max-lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)_84px]'
  return (
    <div className="overflow-hidden">
      <div className={cn('label grid gap-4 border-b border-border px-4 py-2', cols)}>
        <span>Approach and model</span>{!dense && <span className="max-lg:hidden">Set of cases</span>}<span>Measure</span><span className="text-right">Count</span><span className="text-right max-lg:hidden">Started</span>
      </div>
      {loading && Array.from({ length: 6 }, (_, i) => <div key={i} className={cn('px-4', pad)}><Skeleton className="h-4 w-full" /></div>)}
      {!loading && error && <p className="m-0 px-4 py-6 text-[13px] text-muted-foreground">The suite runs did not load. Reload the page to try again.</p>}
      {!loading && !error && !runs.length && <p className="m-0 px-4 py-6 text-[13px] text-muted-foreground">No suite run is on this server yet.</p>}
      {!loading && runs.map((r, i) => (
        <motion.a key={r.evalId} href={consoleLink(`suite/${r.evalId}`)} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3, delay: 0.04 * i }}
          className={cn('group grid items-center gap-4 border-b border-border px-4 text-[13.5px] text-foreground no-underline transition-colors last:border-b-0 hover:bg-accent', cols, pad)}>
          <span className="flex min-w-0 items-center gap-2.5"><ApproachDot id={r.approachId} /><span className="truncate">{r.approach} <span className="text-muted-foreground">· {modelName(r.model)}</span></span></span>
          {!dense && <span className="truncate text-muted-foreground max-lg:hidden">{r.set} · <span className="num text-[12.5px]">{r.suite}</span></span>}
          <span className="truncate text-muted-foreground">{r.head}{dense && <span className="num text-[12px] text-faint"> · {r.suite}</span>}</span>
          <span className="num text-right text-[13px]">{n0(r.k)} <span className="text-faint">of</span> {n0(r.n)}</span>
          <span className="num flex items-center justify-end gap-1.5 whitespace-nowrap text-right text-[12px] text-faint max-lg:hidden">{when(r.started)}<ArrowUpRight size={13} className="opacity-0 transition-opacity group-hover:opacity-100" /></span>
        </motion.a>
      ))}
    </div>
  )
}

// One line of facts under a start panel.
export function Fact({ value, word }: { value: ReactNode; word: string }) {
  return <span className="text-[13px] text-muted-foreground"><span className="num font-semibold text-foreground">{value}</span> {word}</span>
}

export const totalsOf = (b: Benchmark | null) => (b ? b.totals : null)
