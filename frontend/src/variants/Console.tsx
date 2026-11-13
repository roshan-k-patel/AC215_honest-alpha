import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { BenchControls, RETEST_NOTE, RULE_NOTE, useBenchView } from '../components/bench'
import { CommandPalette } from '../components/CommandPalette'
import { ApproachDot, Bar, CountUp, Fact, Logo, StatusPill, scaleFor } from '../components/shared'
import { Kbd, Skeleton } from '../components/ui/misc'
import { FIGURE, approachColor, count, recentRuns, useHome } from '../lib/api'
import { consoleLink, go } from '../lib/router'
import { cn, fix2, modelName, n0, when } from '../lib/utils'

const V = 'console'
type Target = { id: string; act: () => void }

const MENU = [
  { key: '1', id: 'home', label: 'Home', act: () => go(V) },
  { key: '2', id: 'benchmark', label: 'Benchmark', act: () => go(`${V}/benchmark`) },
  { key: '3', id: 'runs', label: 'Runs', act: () => { window.location.href = consoleLink('runs') } },
  { key: '4', id: 'data', label: 'Your data', act: () => { window.location.href = consoleLink('data') } },
  { key: '5', id: 'tests', label: 'Test counts', act: () => { window.location.href = consoleLink('tests') } },
  { key: '6', id: 'ask', label: 'Search transcripts', act: () => { window.location.href = consoleLink('ask') } },
]

// The frame of the item under the cursor. One element with a shared layout id, so it glides from item to item. It
// fades out and back in while it rests, as the cursor of the current console does.
function Cursor({ id }: { id: string }) {
  const reduce = useReducedMotion()
  return (
    <motion.span layoutId={id} className="pointer-events-none absolute inset-0 rounded-md border border-brand bg-[color-mix(in_srgb,var(--brand)_9%,transparent)]" transition={{ type: 'spring', stiffness: 520, damping: 42 }}>
      {!reduce && <motion.span className="absolute inset-[-1px] rounded-md border border-brand" animate={{ opacity: [0.9, 0.1, 0.9] }} transition={{ duration: 1.7, repeat: Infinity, ease: 'easeInOut' }} />}
    </motion.span>
  )
}

function useClock() {
  const [now, setNow] = useState(() => new Date())
  useEffect(() => { const t = setInterval(() => setNow(new Date()), 1000); return () => clearInterval(t) }, [])
  return `${now.toLocaleTimeString('en-GB', { timeZone: 'America/New_York' })} ET`
}

export default function Console({ page }: { page: string }) {
  const h = useHome()
  const v = useBenchView(h.bench.data)
  const clock = useClock()
  const [palette, setPalette] = useState(false)
  const [zone, setZone] = useState<'rail' | 'view'>('view')
  const [rail, setRail] = useState(0)
  const [sel, setSel] = useState(0)
  const b = h.bench.data, t = b?.totals
  const runs = useMemo(() => recentRuns(b), [b])

  // what the arrow keys can reach on this screen, in order
  const targets: Target[] = useMemo(() => (page === 'benchmark'
    ? v.rows.map((r) => ({ id: `row-${r.approach.id}`, act: () => { window.location.href = consoleLink(r.groups[0] ? `suite/${r.groups[0].eval_id}` : 'runs') } }))
    : [
        { id: 'start-bench', act: () => go(`${V}/benchmark`) },
        { id: 'start-data', act: () => { window.location.href = consoleLink('data') } },
        ...runs.map((r) => ({ id: `run-${r.evalId}`, act: () => { window.location.href = consoleLink(`suite/${r.evalId}`) } })),
      ]), [page, v.rows, runs])
  useEffect(() => { setSel(0); setZone('view') }, [page])
  const at = Math.min(sel, Math.max(0, targets.length - 1))
  const current = zone === 'view' ? targets[at]?.id : null
  const view = useRef<HTMLDivElement>(null)
  useEffect(() => { if (current) view.current?.querySelector(`[data-target="${current}"]`)?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }) }, [current])

  const onKey = useCallback((e: KeyboardEvent) => {
    if (palette || e.metaKey || e.ctrlKey || e.altKey) return
    const menu = MENU.find((m) => m.key === e.key)
    if (menu) { e.preventDefault(); menu.act(); return }
    const home = page !== 'benchmark'
    if (zone === 'rail') {
      if (e.key === 'ArrowDown') { e.preventDefault(); setRail((i) => Math.min(MENU.length - 1, i + 1)) }
      else if (e.key === 'ArrowUp') { e.preventDefault(); setRail((i) => Math.max(0, i - 1)) }
      else if (e.key === 'ArrowRight' || e.key === 'Escape') { e.preventDefault(); setZone('view') }
      else if (e.key === 'Enter') { e.preventDefault(); MENU[rail].act(); setZone('view') }
      return
    }
    if (e.key === 'ArrowDown') { e.preventDefault(); setSel(home && at < 2 ? Math.min(targets.length - 1, 2) : Math.min(targets.length - 1, at + 1)) }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setSel(home && at === 2 ? 0 : Math.max(0, at - 1)) }
    else if (e.key === 'ArrowRight') { if (home && at === 0) { e.preventDefault(); setSel(1) } }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); if (home && at === 1) setSel(0); else { setRail(MENU.findIndex((m) => m.id === page)); setZone('rail') } }
    else if (e.key === 'Enter') { e.preventDefault(); targets[at]?.act() }
    else if (e.key === '/') { e.preventDefault(); setPalette(true) }
  }, [palette, zone, rail, at, targets, page])
  useEffect(() => { window.addEventListener('keydown', onKey); return () => window.removeEventListener('keydown', onKey) }, [onKey])

  // an item the cursor can sit on: the mouse moves the cursor to it, and a click does what Enter does
  const item = (id: string, children: ReactNode, className?: string) => {
    const i = targets.findIndex((x) => x.id === id)
    return (
      <div key={id} data-target={id} role="button" tabIndex={-1} onMouseEnter={() => { if (i >= 0) { setSel(i); setZone('view') } }} onClick={() => targets[i]?.act()}
        className={cn('relative cursor-pointer rounded-md border border-border transition-colors', className)}>
        {current === id && <Cursor id="hc-view" />}
        <div className="relative">{children}</div>
      </div>
    )
  }
  const hist = h.history.data, ds = h.datasets.data

  return (
    <div data-variant={V} className="h-full bg-page px-[clamp(16px,4.5vw,96px)] py-[clamp(14px,4vh,44px)] text-foreground max-md:p-0">
      <div className="frame mx-auto flex h-full max-w-[1500px] flex-col">
        <div className="grid-fade pointer-events-none absolute inset-x-0 top-0 h-56" aria-hidden="true" />
        <header className="relative flex h-14 shrink-0 items-center justify-between gap-4 border-b border-border px-6">
          <div className="flex items-center gap-3">
            <Logo />
            <span className="text-[14px] font-semibold tracking-[0.1em] uppercase">Honest Alpha</span>
            <span className="label rounded-full border border-border-strong px-2.5 py-0.5 max-sm:hidden">Research console</span>
          </div>
          <div className="flex items-center gap-5 text-[13px] text-muted-foreground">
            <StatusPill ok={!!h.health.data?.ok} loading={h.health.loading} />
            {t && <span className="max-lg:hidden"><span className="num font-semibold text-foreground">{n0(t.run_folders)}</span> case runs</span>}
            {t && <span className="max-lg:hidden"><span className="num font-semibold text-foreground">{n0(t.groups)}</span> suite runs</span>}
            <span className="num border-l border-border pl-5 text-[12.5px] max-sm:hidden">{clock}</span>
          </div>
        </header>
        <div className="relative flex min-h-0 flex-1 gap-4 p-4">
          <nav className="flex w-60 shrink-0 flex-col gap-1.5 max-md:hidden" aria-label="Main menu">
            <div className="label px-2 pb-1">Menu</div>
            {MENU.map((m, i) => {
              const here = m.id === page, on = zone === 'rail' && rail === i
              return (
                <button key={m.id} type="button" onClick={m.act} onMouseEnter={() => { setRail(i); setZone('rail') }} onMouseLeave={() => setZone('view')} aria-current={here ? 'page' : undefined}
                  className={cn('relative flex h-10 cursor-pointer items-center gap-3 rounded-md border border-border bg-transparent px-2.5 text-left text-[13.5px] transition-colors', here ? 'bg-raise font-medium text-foreground' : 'text-muted-foreground')}>
                  {on && <Cursor id="hc-rail" />}
                  <Kbd className="relative">{m.key}</Kbd><span className="relative">{m.label}</span>
                  {on && <span className="num relative ml-auto text-brand">↵</span>}
                </button>
              )
            })}
            <a href="/console.html" className="mt-auto border-t border-border px-2 pt-3 text-[12.5px] text-faint no-underline hover:text-foreground">The current console ↗</a>
          </nav>
          <section className="flex min-w-0 flex-1 flex-col overflow-hidden rounded-lg border border-border-strong">
            <div className="border-b border-border px-7 pt-5 pb-4">
              <div className="num text-[12px] text-faint"><span className="text-brand">~</span> / Home{page === 'benchmark' ? ' / Benchmark' : ''}</div>
              <h1 className="m-0 mt-1 text-[21px] font-semibold tracking-[-0.02em]">{page === 'benchmark' ? 'Benchmark' : 'Home'}</h1>
              <p className="m-0 mt-0.5 text-[13.5px] text-muted-foreground">{page === 'benchmark' ? 'How each approach and each model did on test cases with a known answer.' : 'Two things you can do here, and what ran lately.'}</p>
            </div>
            <div className="hidden gap-2 border-b border-border px-7 py-2 max-md:flex">
              {MENU.slice(0, 2).map((m) => <button key={m.id} type="button" onClick={m.act} className={cn('h-8 cursor-pointer rounded-md border px-3 text-[13px]', m.id === page ? 'border-border-strong bg-raise text-foreground' : 'border-border bg-transparent text-muted-foreground')}>{m.label}</button>)}
            </div>
            <div ref={view} className="scroll min-h-0 flex-1 overflow-auto px-7 py-6">
              <AnimatePresence mode="wait">
                <motion.div key={page} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.22 }}>
                  {page === 'benchmark' ? (
                    <div className="flex flex-col gap-5">
                      <BenchControls v={v} id="hc" />
                      <div>
                        <div className="label grid grid-cols-[minmax(0,1.3fr)_repeat(3,minmax(0,1.3fr))] gap-6 border-b border-border px-4 pb-2 max-lg:hidden">
                          <span>Approach</span>
                          {FIGURE.map((m) => <span key={m.id}>{m.title}<br /><span className="normal-case tracking-normal">scale 0 to {Math.round(scaleFor(m, v.rows, v.after) * 100)}%</span></span>)}
                        </div>
                        <div className="mt-2 flex flex-col gap-1.5">
                          {h.bench.loading && Array.from({ length: 4 }, (_, k) => <Skeleton key={k} className="h-14 w-full" />)}
                          {v.rows.map((r) => item(`row-${r.approach.id}`, (
                            <div className="grid grid-cols-[minmax(0,1.3fr)_repeat(3,minmax(0,1.3fr))] items-center gap-6 px-4 py-3 max-lg:grid-cols-1 max-lg:gap-2">
                              <div className="min-w-0">
                                <div className="flex items-center gap-2.5 text-[14px] font-medium"><ApproachDot id={r.approach.id} /><span className="truncate">{r.approach.name}</span></div>
                                <div className="num mt-0.5 pl-5 text-[11.5px] text-faint">{n0(r.cases)} cases{r.repeat_runs ? ` · ${n0(r.repeat_runs)} repeat runs left out` : ''}</div>
                              </div>
                              {FIGURE.map((m) => <Bar key={`${m.id}-${v.model}-${v.after}`} compact c={count(m, r.kinds, v.after)} color={approachColor(r.approach.id)} max={scaleFor(m, v.rows, v.after)} label={m.title} />)}
                            </div>
                          )))}
                        </div>
                      </div>
                      <p className="m-0 max-w-[92ch] text-[12.5px] text-faint">{RULE_NOTE} {v.after ? RETEST_NOTE : ''} Enter on a line opens its suite run.</p>
                    </div>
                  ) : (
                    <div className="flex flex-col gap-7">
                      <div className="grid grid-cols-2 gap-4 max-lg:grid-cols-1">
                        {item('start-bench', (
                          <div className="flex min-h-[250px] flex-col px-7 py-6">
                            <h2 className="m-0 text-[21px] font-semibold tracking-[-0.015em]">Benchmark the system</h2>
                            <p className="m-0 mt-2 text-[13.5px]">Test cases where the right answer is known.</p>
                            <p className="m-0 mt-1.5 max-w-[46ch] text-[13.5px] text-muted-foreground">See how often each approach and each model made a false claim, and how many real signals it found.</p>
                            <div className="mt-auto flex min-h-6 flex-wrap gap-x-5 gap-y-1 border-t border-border pt-3">
                              {t ? <><Fact value={<CountUp value={t.groups} />} word="suite runs" /><Fact value={<CountUp value={t.suite_runs} />} word="case runs" /></> : <Skeleton className="h-4 w-44" />}
                            </div>
                            <div className={cn('mt-3 flex h-10 items-center justify-between rounded-md px-4 text-[13.5px] font-medium transition-colors', current === 'start-bench' ? 'bg-primary text-primary-foreground' : 'border border-border text-muted-foreground')}>Open the benchmark <span className="num">→</span></div>
                          </div>
                        ), current === 'start-bench' ? 'bg-raise' : '')}
                        {item('start-data', (
                          <div className="flex min-h-[250px] flex-col px-7 py-6">
                            <h2 className="m-0 text-[21px] font-semibold tracking-[-0.015em]">Find predictors in your data</h2>
                            <p className="m-0 mt-2 text-[13.5px]">Upload a table of firms by month.</p>
                            <p className="m-0 mt-1.5 max-w-[46ch] text-[13.5px] text-muted-foreground">Every test on it is counted. The bar a result must clear rises with the count.</p>
                            <div className="mt-auto flex min-h-6 flex-wrap gap-x-5 gap-y-1 border-t border-border pt-3">
                              {ds ? <><Fact value={n0(ds.length)} word={ds.length === 1 ? 'dataset' : 'datasets'} />{hist && <><Fact value={<CountUp value={hist.count_now} />} word="tests counted" /><Fact value={<CountUp value={hist.bar_now} format={fix2} />} word="is the bar now" /></>}</> : <Skeleton className="h-4 w-52" />}
                            </div>
                            <div className={cn('mt-3 flex h-10 items-center justify-between rounded-md px-4 text-[13.5px] font-medium transition-colors', current === 'start-data' ? 'bg-primary text-primary-foreground' : 'border border-border text-muted-foreground')}>Open your data <span className="num">→</span></div>
                          </div>
                        ), current === 'start-data' ? 'bg-raise' : '')}
                      </div>
                      <div>
                        <div className="flex items-center gap-4"><span className="label">Recent suite runs</span><span className="h-px flex-1 bg-border" /></div>
                        <p className="m-0 mt-2 text-[12.5px] text-faint">The six started most recently. A suite run is one approach and one model over every case of one suite.</p>
                        <div className="mt-3 flex flex-col gap-1.5">
                          {h.bench.loading && Array.from({ length: 6 }, (_, k) => <Skeleton key={k} className="h-10 w-full" />)}
                          {runs.map((r) => item(`run-${r.evalId}`, (
                            <div className="grid grid-cols-[minmax(0,1.5fr)_minmax(0,1.2fr)_minmax(0,1.2fr)_84px_124px] items-center gap-4 px-4 py-2.5 text-[13.5px] max-lg:grid-cols-[minmax(0,1.5fr)_84px]">
                              <span className="flex min-w-0 items-center gap-2.5"><ApproachDot id={r.approachId} /><span className="truncate">{r.approach} <span className="text-muted-foreground">· {modelName(r.model)}</span></span></span>
                              <span className="truncate text-muted-foreground max-lg:hidden">{r.set} · <span className="num text-[12.5px]">{r.suite}</span></span>
                              <span className="truncate text-muted-foreground max-lg:hidden">{r.head}</span>
                              <span className="num text-right text-[13px]">{n0(r.k)} <span className="text-faint">of</span> {n0(r.n)}</span>
                              <span className="num whitespace-nowrap text-right text-[12px] text-faint max-lg:hidden">{when(r.started)}</span>
                            </div>
                          )))}
                        </div>
                      </div>
                    </div>
                  )}
                </motion.div>
              </AnimatePresence>
            </div>
          </section>
        </div>
        <footer className="relative flex shrink-0 flex-wrap items-center gap-x-5 gap-y-2 border-t border-border px-6 py-3 text-[12.5px] text-muted-foreground">
          <span className="num"><span className="text-foreground">ha</span> <span className="text-brand">❯</span></span>
          <span className="flex items-center gap-1.5"><Kbd className={cn(zone === 'view' && 'border-brand text-brand')}>↑ ↓ ← →</Kbd> move</span>
          <span className="flex items-center gap-1.5"><Kbd>Enter</Kbd> open</span>
          <span className="flex items-center gap-1.5"><Kbd>1</Kbd>–<Kbd>6</Kbd> menu</span>
          <span className="flex items-center gap-1.5"><Kbd>/</Kbd> go to</span>
          <span className="ml-auto text-faint max-md:hidden">{zone === 'rail' ? `Menu: ${MENU[rail].label}. Enter to open, → to go back to the screen.` : ''}</span>
        </footer>
      </div>
      <CommandPalette variant={V} bench={h.bench.data} open={palette} setOpen={setPalette} />
    </div>
  )
}
