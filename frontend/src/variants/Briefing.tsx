import { AnimatePresence, motion } from 'motion/react'
import { ArrowRight, ExternalLink, Search } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { BenchControls, RETEST_NOTE, useBenchView } from '../components/bench'
import { CommandPalette } from '../components/CommandPalette'
import { ApproachDot, Appear, CountUp, Logo, RunsTable, StatusPill } from '../components/shared'
import { Button, LinkButton } from '../components/ui/button'
import { Card, CardDescription, CardHeader, CardTitle } from '../components/ui/card'
import { Kbd, Skeleton, Tip } from '../components/ui/misc'
import { FIGURE, approachColor, approachRows, count, newSet, recentRuns, useHome, type Count, type Measure, type Row } from '../lib/api'
import { consoleLink, go } from '../lib/router'
import { cn, fix2, modelName, n0, pct } from '../lib/utils'

const V = 'briefing'
type Home = ReturnType<typeof useHome>

const TABS = [
  { id: 'home', label: 'Home', to: () => go(V) },
  { id: 'benchmark', label: 'Benchmark', to: () => go(`${V}/benchmark`) },
  { id: 'runs', label: 'Runs', href: consoleLink('runs') },
  { id: 'data', label: 'Your data', href: consoleLink('data') },
  { id: 'tests', label: 'Test counts', href: consoleLink('tests') },
  { id: 'ask', label: 'Search transcripts', href: consoleLink('ask') },
]

// One number of the strip under the headline.
function Stat({ label, children, note }: { label: string; children: ReactNode; note?: ReactNode }) {
  return (
    <div className="flex min-w-0 flex-1 flex-col gap-1 px-6 py-4 first:pl-0 max-md:px-0">
      <span className="label">{label}</span>
      <span className="text-[24px] font-semibold leading-8 tracking-[-0.02em]">{children}</span>
      <span className="min-h-[18px] truncate text-[12.5px] text-muted-foreground">{note}</span>
    </div>
  )
}

// Two approaches side by side on one measure: a thin bar and the count for each.
function Pair({ m, a, b }: { m: Measure; a: Row; b: Row }) {
  const ca = count(m, a.kinds), cb = count(m, b.kinds)
  const max = m.type === 'found' ? 1 : Math.min(1, Math.max(0.2, Math.ceil(Math.max(ca && ca.n ? ca.k / ca.n : 0, cb && cb.n ? cb.k / cb.n : 0) * 10) / 10))
  const line = (r: Row, c: Count | null) => (
    <div className="flex items-center gap-3">
      <span className="flex w-36 shrink-0 items-center gap-2 text-[13px] text-muted-foreground"><ApproachDot id={r.approach.id} /><span className="truncate">{r.approach.name}</span></span>
      <div className="relative h-2 min-w-0 flex-1 overflow-hidden rounded-full bg-raise">
        {c && c.n ? <motion.div className="absolute inset-y-0 left-0 rounded-full" style={{ background: approachColor(r.approach.id) }} initial={{ width: 0 }} animate={{ width: `${Math.min(100, (100 * c.k) / c.n / max)}%` }} transition={{ duration: 0.9, ease: [0.2, 0.8, 0.2, 1] }} /> : null}
      </div>
      <span className="num w-24 shrink-0 text-right text-[13px]">{c && c.n ? <>{n0(c.k)} <span className="text-faint">of</span> {n0(c.n)}</> : <span className="text-faint">no cases</span>}</span>
    </div>
  )
  return (
    <div className="flex min-w-0 flex-col gap-3">
      <div className="flex items-baseline justify-between gap-3"><span className="text-[14px] font-medium">{m.title}</span><span className="text-[11.5px] text-faint">{m.better === 'lower' ? 'lower is better' : 'higher is better'}</span></div>
      {line(a, ca)}
      {line(b, cb)}
    </div>
  )
}

function HomePage({ h }: { h: Home }) {
  const b = h.bench.data, t = b?.totals, set = newSet(b)
  const model = set?.models[0] ?? null
  const rows = approachRows(b, model)
  const free = rows.find((r) => r.approach.id === 'free_agent'), full = rows.find((r) => r.approach.id === 'pipeline_full')
  const hist = h.history.data, ds = h.datasets.data
  return (
    <div className="flex flex-col gap-6">
      <Appear>
        <Card className="overflow-hidden">
          <div className="flex flex-wrap items-end justify-between gap-4 px-7 pt-6">
            <div>
              <div className="label">The benchmark at a glance</div>
              <h1 className="m-0 mt-2 text-[26px] font-semibold tracking-[-0.02em]">The free agent beside the full pipeline</h1>
              <p className="m-0 mt-1.5 text-[13.5px] text-muted-foreground">New cases{model ? ` · ${modelName(model)}` : ''} · counted over the first run of every case, as each approach claimed.</p>
            </div>
            <Button onClick={() => go(`${V}/benchmark`)}>Open the benchmark <ArrowRight size={15} /></Button>
          </div>
          <div className="grid grid-cols-3 gap-x-10 gap-y-6 px-7 py-6 max-lg:grid-cols-1">
            {h.bench.loading && FIGURE.map((m) => <Skeleton key={m.id} className="h-20 w-full" />)}
            {!h.bench.loading && free && full && FIGURE.map((m) => <Pair key={m.id} m={m} a={free} b={full} />)}
            {!h.bench.loading && !(free && full) && <p className="col-span-3 m-0 text-[13.5px] text-muted-foreground">The comparison did not load. Open the benchmark for every approach.</p>}
          </div>
          <div className="flex flex-wrap border-t border-border px-7 max-md:flex-col [&>*+*]:border-l [&>*+*]:border-border max-md:[&>*+*]:border-l-0">
            <Stat label="Case runs" note={t ? <><span className="num">{n0(t.scored_runs)}</span> scored</> : ''}>{h.bench.loading ? <Skeleton className="h-7 w-20" /> : <CountUp value={t?.run_folders} />}</Stat>
            <Stat label="Suite runs" note="One approach and one model over a suite">{h.bench.loading ? <Skeleton className="h-7 w-14" /> : <CountUp value={t?.groups} />}</Stat>
            <Stat label="Tests counted" note="Every test through the counted door">{h.log.loading ? <Skeleton className="h-7 w-24" /> : <CountUp value={h.log.data?.summary.tests} />}</Stat>
            <Stat label="Bar on your data" note={hist ? <><span className="num">{n0(hist.count_now)}</span> tests counted so far</> : ds && !ds.length ? 'No dataset yet' : ''}>{h.datasets.loading || h.history.loading ? <Skeleton className="h-7 w-16" /> : <CountUp value={hist?.bar_now} format={fix2} />}</Stat>
          </div>
        </Card>
      </Appear>
      <div className="grid grid-cols-[minmax(0,2fr)_minmax(0,1fr)] gap-6 max-xl:grid-cols-1">
        <Appear delay={0.08}>
          <Card>
            <CardHeader><div><CardTitle>Recent suite runs</CardTitle><CardDescription>The six started most recently. A line opens the suite run.</CardDescription></div><LinkButton variant="ghost" size="sm" href={consoleLink('runs')}>All runs <ExternalLink size={13} /></LinkButton></CardHeader>
            <RunsTable dense runs={recentRuns(b)} loading={h.bench.loading} error={h.bench.error} />
          </Card>
        </Appear>
        <Appear delay={0.14} className="flex flex-col gap-4">
          <Card className="p-5">
            <CardTitle>Benchmark the system</CardTitle>
            <CardDescription>Test cases where the right answer is known. See how often each approach made a false claim, and how many real signals it found.</CardDescription>
            <Button className="mt-4 w-full justify-between" onClick={() => go(`${V}/benchmark`)}>Open the benchmark <ArrowRight size={15} /></Button>
          </Card>
          <Card className="p-5">
            <CardTitle>Find predictors in your data</CardTitle>
            <CardDescription>Upload a table of firms by month. Every test on it is counted, and the bar a result must clear rises with the count.</CardDescription>
            <LinkButton variant="outline" className="mt-4 w-full justify-between" href={consoleLink('data')}>Open your data <ArrowRight size={15} /></LinkButton>
          </Card>
        </Appear>
      </div>
    </div>
  )
}

// One cell of the matrix: the count, its share, and a thin bar. The best share of its column is marked.
function Cell({ c, best, color, max }: { c: Count | null; best: boolean; color: string; max: number }) {
  if (!c || !c.n) return <div className="text-[12.5px] text-faint">no such cases</div>
  return (
    <Tip text={<span><b className="num">{n0(c.k)} of {n0(c.n)}</b> ({pct(c.k, c.n)}){c.after != null ? <><br /><span className="text-muted-foreground">After the re-test: <span className="num">{n0(c.after)} of {n0(c.n)}</span></span></> : null}</span>}>
      <div className="cursor-default">
        <div className="flex items-baseline gap-2">
          <span className={cn('num text-[17px] font-semibold', best && 'text-brand')}>{n0(c.k)}</span>
          <span className="num text-[12.5px] text-faint">of {n0(c.n)}</span>
          <span className="num ml-auto text-[12.5px] text-muted-foreground">{pct(c.k, c.n)}</span>
        </div>
        <div className="relative mt-2 h-1.5 overflow-hidden rounded-full bg-raise">
          <motion.div className="absolute inset-y-0 left-0 rounded-full" style={{ background: color }} initial={{ width: 0 }} animate={{ width: `${Math.min(100, (100 * c.k) / c.n / max)}%` }} transition={{ duration: 0.8, ease: [0.2, 0.8, 0.2, 1] }} />
        </div>
      </div>
    </Tip>
  )
}

function BenchmarkPage({ h }: { h: Home }) {
  const v = useBenchView(h.bench.data)
  // the best share of each column: the lowest for false claims, the highest for signals found
  const best = (m: Measure) => {
    const shares = v.rows.map((r) => { const c = count(m, r.kinds, v.after); return c && c.n ? c.k / c.n : null })
    const known = shares.filter((s): s is number => s != null)
    if (known.length < 2) return -1
    const target = m.better === 'lower' ? Math.min(...known) : Math.max(...known)
    return shares.filter((s) => s === target).length === 1 ? shares.indexOf(target) : -1
  }
  const scale = (m: Measure) => (m.type === 'found' ? 1 : Math.min(1, Math.max(0.2, Math.ceil(Math.max(0, ...v.rows.map((r) => { const c = count(m, r.kinds, v.after); return c && c.n ? c.k / c.n : 0 })) * 10) / 10)))
  const cols = 'grid-cols-[minmax(0,1.15fr)_repeat(3,minmax(0,1.2fr))_minmax(0,0.6fr)_minmax(0,0.6fr)]'
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="label">New cases</div>
          <h1 className="m-0 mt-2 text-[26px] font-semibold tracking-[-0.02em]">Benchmark</h1>
          <p className="m-0 mt-1.5 text-[13.5px] text-muted-foreground">How each approach and each model did on test cases with a known answer.</p>
        </div>
        <BenchControls v={v} id="br" />
      </div>
      <Appear>
        <Card className="overflow-x-auto">
          <div className="min-w-[860px]">
            <div className={cn('label grid gap-6 border-b border-border px-6 py-3', cols)}>
              <span>Approach</span>
              {FIGURE.map((m) => <span key={m.id}>{m.title}<br /><span className="normal-case tracking-normal">{m.better === 'lower' ? 'lower is better' : 'higher is better'}</span></span>)}
              <span className="text-right">Cost<br /><span className="normal-case tracking-normal">per run</span></span>
              <span className="text-right">Time<br /><span className="normal-case tracking-normal">per run</span></span>
            </div>
            {h.bench.loading && Array.from({ length: 4 }, (_, k) => <div key={k} className="px-6 py-4"><Skeleton className="h-10 w-full" /></div>)}
            {v.rows.map((r, i) => (
              <motion.a key={`${r.approach.id}-${v.model}`} href={r.groups[0] ? consoleLink(`suite/${r.groups[0].eval_id}`) : consoleLink('runs')} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3, delay: 0.05 * i }}
                className={cn('grid items-center gap-6 border-b border-border px-6 py-4 text-foreground no-underline transition-colors last:border-b-0 hover:bg-accent', cols)}>
                <div className="min-w-0">
                  <div className="flex items-center gap-2.5 text-[14.5px] font-medium"><ApproachDot id={r.approach.id} /><span className="truncate">{r.approach.name}</span></div>
                  <div className="num mt-1 pl-5 text-[11.5px] text-faint">{n0(r.cases)} cases</div>
                </div>
                {FIGURE.map((m) => <Cell key={`${m.id}-${v.after}`} c={count(m, r.kinds, v.after)} best={best(m) === i} color={approachColor(r.approach.id)} max={scale(m)} />)}
                <span className="num text-right text-[13.5px]">{r.cost_per_run != null ? `$${r.cost_per_run.toFixed(3)}` : '—'}</span>
                <span className="num text-right text-[13.5px]">{r.seconds_per_run != null ? `${r.seconds_per_run.toFixed(1)} s` : '—'}</span>
              </motion.a>
            ))}
          </div>
        </Card>
      </Appear>
      <p className="m-0 max-w-[96ch] text-[12.5px] text-faint">Counted over the first run of every case in the new suites. The number in violet is the best share in its column: the lowest for false claims and the highest for signals found. {v.after ? RETEST_NOTE : ''} A line opens its suite run.</p>
    </div>
  )
}

export default function Briefing({ page }: { page: string }) {
  const h = useHome()
  const [palette, setPalette] = useState(false)
  return (
    <div data-variant={V} className="flex h-full flex-col bg-background text-foreground">
      <header className="shrink-0 border-b border-border">
        <div className="mx-auto flex h-14 max-w-[1320px] items-center justify-between gap-6 px-8 max-md:px-4">
          <div className="flex items-center gap-3"><Logo /><span className="text-[14px] font-semibold tracking-[0.08em] uppercase">Honest Alpha</span></div>
          <div className="flex items-center gap-5">
            <button type="button" onClick={() => setPalette(true)} className="flex h-8 cursor-pointer items-center gap-2 rounded-md border border-border bg-card px-3 text-[13px] text-faint transition-colors hover:border-border-strong">
              <Search size={14} /><span className="max-md:hidden">Go to</span><span className="flex gap-1 max-md:hidden"><Kbd>⌘</Kbd><Kbd>K</Kbd></span>
            </button>
            <StatusPill ok={!!h.health.data?.ok} loading={h.health.loading} />
          </div>
        </div>
        <nav className="scroll mx-auto flex max-w-[1320px] gap-1 overflow-x-auto px-6 max-md:px-2" aria-label="Main menu">
          {TABS.map((t) => {
            const on = t.id === page
            const cls = cn('relative flex h-10 shrink-0 cursor-pointer items-center gap-1.5 border-0 bg-transparent px-3 text-[13.5px] no-underline transition-colors', on ? 'font-medium text-foreground' : 'text-muted-foreground hover:text-foreground')
            const inner = <>{t.label}{t.href && <ExternalLink size={11} className="text-faint" />}{on && <motion.span layoutId="br-tab" className="absolute inset-x-2 bottom-0 h-0.5 rounded-full bg-foreground" transition={{ type: 'spring', stiffness: 480, damping: 40 }} />}</>
            return t.href ? <a key={t.id} href={t.href} className={cls}>{inner}</a> : <button key={t.id} type="button" onClick={t.to} className={cls} aria-current={on ? 'page' : undefined}>{inner}</button>
          })}
        </nav>
      </header>
      <main className="scroll min-h-0 flex-1 overflow-auto">
        <div className="mx-auto max-w-[1320px] px-8 py-8 max-md:px-4">
          <AnimatePresence mode="wait">
            <motion.div key={page} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.22 }}>
              {page === 'benchmark' ? <BenchmarkPage h={h} /> : <HomePage h={h} />}
            </motion.div>
          </AnimatePresence>
        </div>
      </main>
      <CommandPalette variant={V} bench={h.bench.data} open={palette} setOpen={setPalette} />
    </div>
  )
}
