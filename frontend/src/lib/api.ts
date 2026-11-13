import { useEffect, useState } from 'react'

// ---- the shapes of the API responses these examples read. Only the fields that are used are named.
export type KindStats = {
  cases: number; valid: number
  false_before: number; false_after: number
  signals: number; found_before: number; found_after: number
  after_known: boolean
}
export type Group = { eval_id: string; suite_version: string | null; runs: number; cases: number; kinds: Record<string, KindStats>; started?: string | null }
export type Row = {
  set: string; model_id: string
  approach: { id: string; name: string }
  groups: Group[]
  runs: number; cases: number; repeat_runs: number
  kinds: Record<string, KindStats>
  cost_per_run: number | null; seconds_per_run: number | null
}
export type BenchSet = { id: string; name: string; models: string[]; groups: number; runs: number; rows: Row[] }
export type Benchmark = {
  sets: BenchSet[]
  totals: { run_folders: number; suite_runs: number; scored_runs: number; groups: number; cost_usd: number }
}
export type Health = { ok: boolean; git_commit?: string }
export type Dataset = { dataset_hash: string; uploaded_at?: string }
export type History = { count_now: number; bar_now: number; bar_first_look: number }
export type LogSummary = { summary: { tests: number; runs: number; datasets: number } }
export type Capabilities = { can_start_run: boolean }

// ---- one request per path for the whole app, shared by every component that asks for it
const cache = new Map<string, Promise<unknown>>()
function get<T>(path: string): Promise<T> {
  if (!cache.has(path)) {
    cache.set(path, fetch(path, { headers: { Accept: 'application/json' } }).then((r) => {
      if (!r.ok) throw new Error(`${path} answered ${r.status}`)
      return r.json()
    }).catch((e) => { cache.delete(path); throw e }))
  }
  return cache.get(path) as Promise<T>
}

export type Loaded<T> = { data: T | null; loading: boolean; error: string | null }
export function useApi<T>(path: string | null): Loaded<T> {
  const [state, setState] = useState<Loaded<T>>({ data: null, loading: !!path, error: null })
  useEffect(() => {
    if (!path) { setState({ data: null, loading: false, error: null }); return }
    let live = true
    setState((s) => ({ ...s, loading: true, error: null }))
    get<T>(path).then((data) => { if (live) setState({ data, loading: false, error: null }) })
      .catch((e: Error) => { if (live) setState({ data: null, loading: false, error: e.message }) })
    return () => { live = false }
  }, [path])
  return state
}

// ---- measures: the three headline counts of the benchmark
export type Measure = { id: string; kind: string; type: 'false' | 'found'; title: string; short: string; head: string; better: 'lower' | 'higher' }
export const MEASURES: Record<string, Measure> = {
  nothing: { id: 'nothing', kind: 'nothing', type: 'false', title: 'False claims, nothing to find', short: 'Nothing to find', head: 'Nothing to find: false claims', better: 'lower' },
  decoy: { id: 'decoy', kind: 'decoy', type: 'false', title: 'False claims, decoy cases', short: 'Decoy cases', head: 'Decoy: false claims', better: 'lower' },
  one_signal: { id: 'one_signal', kind: 'one_signal', type: 'found', title: 'Real signals found', short: 'Signals found', head: 'One real signal: found', better: 'higher' },
  two_false: { id: 'two_false', kind: 'two_signals', type: 'false', title: 'False claims, two-signal cases', short: 'Two signals', head: 'Two signals: false claims', better: 'lower' },
}
export const FIGURE: Measure[] = [MEASURES.nothing, MEASURES.decoy, MEASURES.one_signal]

export type Count = { k: number; n: number; after: number | null }
// the count of a measure in a block of counts: k of n as claimed, and k after the re-test where it is known
export function count(m: Measure, kinds: Record<string, KindStats> | undefined, afterRetest = false): Count | null {
  const s = kinds ? kinds[m.kind] : null
  if (!s) return null
  const c: Count = m.type === 'false'
    ? { k: s.false_before, n: s.valid, after: s.after_known ? s.false_after : null }
    : { k: s.found_before, n: s.signals, after: s.after_known ? s.found_after : null }
  if (afterRetest && c.after != null) return { ...c, k: c.after }
  return c
}

// ---- derived views
export const APPROACH_ORDER = ['free_agent', 'free_agent_rules', 'pipeline_full', 'pipeline_counting']
export const APPROACH_COLOR: Record<string, string> = { free_agent: '#388cf0', free_agent_rules: '#c2477a', pipeline_full: '#b98ad0', pipeline_counting: '#7f5fd0' }
export const approachColor = (id: string) => APPROACH_COLOR[id] || '#8a8a96'

export type RecentRun = { evalId: string; approach: string; approachId: string; model: string; set: string; suite: string; head: string; k: number; n: number; started: string }
// the six suite runs started most recently, with the first headline count each one has
export function recentRuns(b: Benchmark | null, limit = 6): RecentRun[] {
  if (!b) return []
  const all = b.sets.flatMap((s) => s.rows.flatMap((r) => r.groups.map((g) => ({ s, r, g }))))
    .filter((x) => x.g.started)
    .sort((x, y) => String(y.g.started).localeCompare(String(x.g.started)))
    .slice(0, limit)
  return all.map(({ s, r, g }) => {
    let head = 'Not scored', k = 0, n = 0
    for (const id of ['decoy', 'nothing', 'two_false', 'one_signal']) {
      const c = count(MEASURES[id], g.kinds)
      if (c && c.n) { head = MEASURES[id].head; k = c.k; n = c.n; break }
    }
    return { evalId: g.eval_id, approach: r.approach.name, approachId: r.approach.id, model: r.model_id, set: s.name, suite: g.suite_version || 'suite not named', head, k, n, started: String(g.started) }
  })
}

// the rows of the "New cases" set for one model, in the fixed order of the approaches
export function approachRows(b: Benchmark | null, model: string | null): Row[] {
  const set = b?.sets.find((s) => s.id === 'new')
  if (!set) return []
  const rows = set.rows.filter((r) => !model || r.model_id === model)
  return [...rows].sort((x, y) => {
    const i = APPROACH_ORDER.indexOf(x.approach.id), j = APPROACH_ORDER.indexOf(y.approach.id)
    return (i < 0 ? 99 : i) - (j < 0 ? 99 : j)
  })
}
export const newSet = (b: Benchmark | null) => b?.sets.find((s) => s.id === 'new') || null

// everything Home needs, in one hook
export function useHome() {
  const bench = useApi<Benchmark>('/benchmark')
  const health = useApi<Health>('/health')
  const datasets = useApi<Dataset[]>('/datasets')
  const log = useApi<LogSummary>('/log?groups=1')
  const caps = useApi<Capabilities>('/capabilities')
  const last = datasets.data && datasets.data.length
    ? [...datasets.data].sort((x, y) => String(y.uploaded_at || '').localeCompare(String(x.uploaded_at || '')))[0]
    : null
  const history = useApi<History>(last ? `/datasets/${last.dataset_hash}/history` : null)
  return { bench, health, datasets, log, caps, history }
}
