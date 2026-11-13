import { AnimatePresence, motion } from 'motion/react'
import { BarChart3, Database, ExternalLink, FileSearch, Home as HomeIcon, ListChecks, ListTree, PanelLeftClose, PanelLeftOpen, Search } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { BenchControls, RETEST_NOTE, RULE_NOTE, useBenchView } from '../components/bench'
import { CommandPalette } from '../components/CommandPalette'
import { ApproachDot, Appear, Bar, CountUp, Fact, Logo, RunsTable, StatusPill, scaleFor } from '../components/shared'
import { Button, LinkButton } from '../components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card'
import { Badge, Kbd, Skeleton } from '../components/ui/misc'
import { FIGURE, approachColor, count, recentRuns, useHome } from '../lib/api'
import { consoleLink, go } from '../lib/router'
import { cn, fix2, n0 } from '../lib/utils'

const V = 'workspace'
type Home = ReturnType<typeof useHome>

const NAV = [
  { id: 'home', label: 'Home', icon: HomeIcon, to: () => go(V) },
  { id: 'benchmark', label: 'Benchmark', icon: BarChart3, to: () => go(`${V}/benchmark`) },
  { id: 'runs', label: 'Runs', icon: ListTree, href: consoleLink('runs') },
  { id: 'data', label: 'Your data', icon: Database, href: consoleLink('data') },
  { id: 'tests', label: 'Test counts', icon: ListChecks, href: consoleLink('tests') },
  { id: 'ask', label: 'Search transcripts', icon: FileSearch, href: consoleLink('ask') },
]

function Sidebar({ page, open, setOpen, h }: { page: string; open: boolean; setOpen: (v: boolean) => void; h: Home }) {
  const t = h.bench.data?.totals
  const counts: Record<string, string> = { runs: t ? n0(t.run_folders) : '', data: h.datasets.data ? n0(h.datasets.data.length) : '' }
  return (
    <motion.aside animate={{ width: open ? 236 : 60 }} transition={{ type: 'spring', stiffness: 420, damping: 40 }} className="flex shrink-0 flex-col overflow-hidden border-r border-border bg-background max-md:hidden">
      <div className="flex h-14 items-center gap-3 px-4">
        <Logo />
        {open && <span className="truncate text-[13.5px] font-semibold tracking-[0.08em] uppercase">Honest Alpha</span>}
      </div>
      <nav className="flex flex-1 flex-col gap-0.5 px-2 py-2" aria-label="Main menu">
        {open && <div className="label px-2.5 pb-1.5">Console</div>}
        {NAV.map((n) => {
          const on = n.id === page
          const inner = (
            <>
              {on && <motion.span layoutId="ws-nav" className="absolute inset-0 rounded-md border border-border-strong bg-raise" transition={{ type: 'spring', stiffness: 480, damping: 40 }} />}
              <n.icon size={16} className="relative shrink-0" />
              {open && <span className="relative truncate">{n.label}</span>}
              {open && counts[n.id] && <span className="num relative ml-auto text-[11.5px] text-faint">{counts[n.id]}</span>}
              {open && n.href && !counts[n.id] && <ExternalLink size={12} className="relative ml-auto text-faint opacity-0 transition-opacity group-hover:opacity-100" />}
            </>
          )
          const cls = cn('group relative flex h-9 cursor-pointer items-center gap-3 rounded-md px-2.5 text-[13.5px] no-underline transition-colors', on ? 'font-medium text-foreground' : 'text-muted-foreground hover:bg-accent hover:text-foreground')
          return n.href
            ? <a key={n.id} href={n.href} className={cls} title={open ? undefined : n.label}>{inner}</a>
            : <button key={n.id} type="button" onClick={n.to} className={cn(cls, 'w-full border-0 bg-transparent text-left')} title={open ? undefined : n.label} aria-current={on ? 'page' : undefined}>{inner}</button>
        })}
      </nav>
      <div className="flex items-center justify-between gap-2 border-t border-border px-3 py-3">
        {open && <span className="num truncate text-[11.5px] text-faint">{h.health.data?.git_commit ? `build ${h.health.data.git_commit.slice(0, 7)}` : ''}</span>}
        <Button variant="ghost" size="icon" onClick={() => setOpen(!open)} aria-label={open ? 'Narrow the side bar' : 'Widen the side bar'}>
          {open ? <PanelLeftClose size={16} /> : <PanelLeftOpen size={16} />}
        </Button>
      </div>
    </motion.aside>
  )
}

function Kpi({ label, value, format, note, loading, delay }: { label: string; value: number | null | undefined; format?: (n: number) => string; note: ReactNode; loading: boolean; delay: number }) {
  return (
    <Appear delay={delay}>
      <Card className="h-full px-5 py-4">
        <div className="label">{label}</div>
        <div className="mt-2 h-9 text-[28px] font-semibold leading-9 tracking-[-0.02em]">{loading ? <Skeleton className="h-8 w-24" /> : <CountUp value={value} format={format} />}</div>
        <div className="mt-1 min-h-5 text-[12.5px] text-muted-foreground">{note}</div>
      </Card>
    </Appear>
  )
}

function HomePage({ h }: { h: Home }) {
  const b = h.bench.data, t = b?.totals
  const hist = h.history.data, ds = h.datasets.data
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="m-0 text-[22px] font-semibold tracking-[-0.02em]">Home</h1>
        <p className="m-0 mt-1 text-muted-foreground">Two things you can do here, and what ran lately.</p>
      </div>
      <div className="grid grid-cols-4 gap-4 max-xl:grid-cols-2 max-sm:grid-cols-1">
        <Kpi delay={0} label="Case runs" value={t?.run_folders} loading={h.bench.loading} note={t ? <><span className="num">{n0(t.scored_runs)}</span> scored</> : ''} />
        <Kpi delay={0.05} label="Suite runs" value={t?.groups} loading={h.bench.loading} note="One approach and one model over a suite" />
        <Kpi delay={0.1} label="Tests counted" value={h.log.data?.summary.tests} loading={h.log.loading} note="Every test through the counted door" />
        <Kpi delay={0.15} label="Bar on your data" value={hist?.bar_now} format={fix2} loading={h.datasets.loading || h.history.loading} note={hist ? <><span className="num">{n0(hist.count_now)}</span> tests counted so far</> : ds && !ds.length ? 'No dataset yet' : ''} />
      </div>
      <div className="grid grid-cols-2 gap-4 max-lg:grid-cols-1">
        <Appear delay={0.12}>
          <Card className="flex h-full flex-col border-border-strong bg-raise">
            <CardHeader><div><CardTitle className="text-[17px]">Benchmark the system</CardTitle><CardDescription>Test cases where the right answer is known.</CardDescription></div><BarChart3 size={18} className="text-brand" /></CardHeader>
            <CardContent className="flex flex-1 flex-col">
              <p className="m-0 max-w-[52ch] text-[13.5px] text-muted-foreground">See how often each approach and each model made a false claim, and how many real signals it found.</p>
              <div className="mt-auto pt-5"><div className="flex min-h-6 flex-wrap items-center gap-x-5 gap-y-1 border-t border-border pt-3">
                {t ? <><Fact value={n0(t.groups)} word="suite runs" /><Fact value={n0(t.suite_runs)} word="case runs" /></> : <Skeleton className="h-4 w-48" />}
              </div></div>
              <Button className="mt-4 w-full justify-between" size="lg" onClick={() => go(`${V}/benchmark`)}>Open the benchmark <span aria-hidden="true">→</span></Button>
            </CardContent>
          </Card>
        </Appear>
        <Appear delay={0.17}>
          <Card className="flex h-full flex-col">
            <CardHeader><div><CardTitle className="text-[17px]">Find predictors in your data</CardTitle><CardDescription>Upload a table of firms by month.</CardDescription></div><Database size={18} className="text-faint" /></CardHeader>
            <CardContent className="flex flex-1 flex-col">
              <p className="m-0 max-w-[52ch] text-[13.5px] text-muted-foreground">Every test on it is counted. The bar a result must clear rises with the count.</p>
              <div className="mt-auto pt-5"><div className="flex min-h-6 flex-wrap items-center gap-x-5 gap-y-1 border-t border-border pt-3">
                {ds ? <><Fact value={n0(ds.length)} word={ds.length === 1 ? 'dataset' : 'datasets'} />{hist && <><Fact value={n0(hist.count_now)} word="tests counted" /><Fact value={fix2(hist.bar_now)} word="is the bar now" /></>}</> : <Skeleton className="h-4 w-56" />}
              </div></div>
              <LinkButton variant="outline" size="lg" className="mt-4 w-full justify-between" href={consoleLink('data')}>Open your data <span aria-hidden="true">→</span></LinkButton>
            </CardContent>
          </Card>
        </Appear>
      </div>
      <Appear delay={0.22}>
        <Card>
          <CardHeader><div><CardTitle>Recent suite runs</CardTitle><CardDescription>The six started most recently. A line opens the suite run.</CardDescription></div><LinkButton variant="ghost" size="sm" href={consoleLink('runs')}>All runs <ExternalLink size={13} /></LinkButton></CardHeader>
          <RunsTable runs={recentRuns(b)} loading={h.bench.loading} error={h.bench.error} />
        </Card>
      </Appear>
    </div>
  )
}

function BenchmarkPage({ h }: { h: Home }) {
  const v = useBenchView(h.bench.data)
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="m-0 text-[22px] font-semibold tracking-[-0.02em]">Benchmark</h1>
          <p className="m-0 mt-1 text-muted-foreground">How each approach and each model did on test cases with a known answer.</p>
        </div>
        <BenchControls v={v} id="ws" />
      </div>
      <div className="grid grid-cols-3 gap-4 max-xl:grid-cols-1">
        {FIGURE.map((m, i) => {
          const max = scaleFor(m, v.rows, v.after)
          return (
            <Appear key={m.id} delay={0.06 * i}>
              <Card className="h-full">
                <CardHeader>
                  <div><CardTitle>{m.title}</CardTitle><CardDescription>Scale: 0 to {Math.round(max * 100)}%</CardDescription></div>
                  <Badge>{m.better === 'lower' ? 'lower is better' : 'higher is better'}</Badge>
                </CardHeader>
                <CardContent className="flex flex-col gap-3.5">
                  {h.bench.loading && Array.from({ length: 4 }, (_, k) => <Skeleton key={k} className="h-8 w-full" />)}
                  {v.rows.map((r) => (
                    <div key={`${r.approach.id}-${v.model}-${v.after}`} className="flex flex-col gap-1.5">
                      <div className="flex items-center gap-2 text-[13px]"><ApproachDot id={r.approach.id} />{r.approach.name}</div>
                      <Bar c={count(m, r.kinds, v.after)} color={approachColor(r.approach.id)} max={max} label={m.title} />
                    </div>
                  ))}
                </CardContent>
              </Card>
            </Appear>
          )
        })}
      </div>
      <p className="m-0 max-w-[90ch] text-[12.5px] text-faint">{RULE_NOTE} {v.after ? RETEST_NOTE : ''}</p>
      <Appear delay={0.2}>
        <Card>
          <CardHeader><div><CardTitle>Each approach in the new suites</CardTitle><CardDescription>Cases, repeat runs, and what one run costs and takes.</CardDescription></div></CardHeader>
          <div className="label grid grid-cols-[minmax(0,1.6fr)_repeat(4,minmax(0,1fr))] gap-4 border-b border-border px-5 py-2"><span>Approach</span><span className="text-right">Cases</span><span className="text-right">Repeat runs</span><span className="text-right">Cost per run</span><span className="text-right">Seconds per run</span></div>
          {v.rows.map((r) => (
            <a key={r.approach.id} href={r.groups[0] ? consoleLink(`suite/${r.groups[0].eval_id}`) : consoleLink('runs')} className="grid grid-cols-[minmax(0,1.6fr)_repeat(4,minmax(0,1fr))] items-center gap-4 border-b border-border px-5 py-2.5 text-[13.5px] text-foreground no-underline transition-colors last:border-b-0 hover:bg-accent">
              <span className="flex items-center gap-2.5"><ApproachDot id={r.approach.id} />{r.approach.name}</span>
              <span className="num text-right">{n0(r.cases)}</span>
              <span className="num text-right text-muted-foreground">{n0(r.repeat_runs)}</span>
              <span className="num text-right">{r.cost_per_run != null ? `$${r.cost_per_run.toFixed(3)}` : '—'}</span>
              <span className="num text-right">{r.seconds_per_run != null ? r.seconds_per_run.toFixed(1) : '—'}</span>
            </a>
          ))}
        </Card>
      </Appear>
    </div>
  )
}

export default function Workspace({ page }: { page: string }) {
  const h = useHome()
  const [open, setOpen] = useState(true)
  const [palette, setPalette] = useState(false)
  const t = h.bench.data?.totals
  return (
    <div data-variant={V} className="flex h-full bg-background text-foreground">
      <Sidebar page={page} open={open} setOpen={setOpen} h={h} />
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 shrink-0 items-center justify-between gap-4 border-b border-border px-6">
          <nav className="flex items-center gap-2 text-[13px] text-muted-foreground max-md:hidden" aria-label="Where you are">
            <button type="button" className="cursor-pointer border-0 bg-transparent p-0 text-muted-foreground hover:text-foreground" onClick={() => go(V)}>Home</button>
            {page !== 'home' && <><span className="text-faint">/</span><span className="text-foreground">Benchmark</span></>}
          </nav>
          <div className="hidden gap-1 max-md:flex">
            <Button variant={page === 'home' ? 'outline' : 'ghost'} size="sm" onClick={() => go(V)}>Home</Button>
            <Button variant={page === 'benchmark' ? 'outline' : 'ghost'} size="sm" onClick={() => go(`${V}/benchmark`)}>Benchmark</Button>
          </div>
          <div className="flex items-center gap-5">
            <button type="button" onClick={() => setPalette(true)} className="flex h-8 w-64 cursor-pointer items-center gap-2 rounded-md border border-border bg-card px-3 text-[13px] text-faint transition-colors hover:border-border-strong max-lg:w-auto">
              <Search size={14} /><span className="max-lg:hidden">Go to a screen or a run</span><span className="ml-auto flex gap-1 max-lg:hidden"><Kbd>⌘</Kbd><Kbd>K</Kbd></span>
            </button>
            <StatusPill ok={!!h.health.data?.ok} loading={h.health.loading} />
            {t && <span className="text-[13px] text-muted-foreground max-xl:hidden"><span className="num font-semibold text-foreground">{n0(t.run_folders)}</span> case runs</span>}
          </div>
        </header>
        <main className="scroll min-h-0 flex-1 overflow-auto px-6 py-6">
          <div className="mx-auto max-w-[1280px]">
            <AnimatePresence mode="wait">
              <motion.div key={page} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.22 }}>
                {page === 'benchmark' ? <BenchmarkPage h={h} /> : <HomePage h={h} />}
              </motion.div>
            </AnimatePresence>
          </div>
        </main>
      </div>
      <CommandPalette variant={V} bench={h.bench.data} open={palette} setOpen={setPalette} />
    </div>
  )
}
