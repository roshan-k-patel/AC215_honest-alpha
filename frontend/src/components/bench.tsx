import { useState } from 'react'
import { approachRows, newSet, type Benchmark } from '../lib/api'
import { modelName } from '../lib/utils'
import { Segmented, Toggle } from './ui/misc'

// The two choices every Benchmark screen has: which model, and whether counts are as claimed or after the re-test.
export function useBenchView(b: Benchmark | null) {
  const set = newSet(b)
  const [chosen, setModel] = useState<string | null>(null)
  const [after, setAfter] = useState(false)
  // the first model of the set stands until one is chosen, so no screen ever shows the rows of two models at once
  const model = chosen ?? set?.models[0] ?? null
  return { set, model, setModel, after, setAfter, rows: model ? approachRows(b, model) : [] }
}
export type BenchView = ReturnType<typeof useBenchView>

export function BenchControls({ v, id }: { v: BenchView; id: string }) {
  if (!v.set || !v.model) return null
  return (
    <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
      <Segmented id={id} value={v.model} onChange={v.setModel} options={v.set.models.map((m) => ({ value: m, label: modelName(m) }))} />
      <Toggle checked={v.after} onChange={v.setAfter} label="After the re-test" />
    </div>
  )
}

export const RETEST_NOTE = 'The re-test: our software tests each claim once on months the run never saw and drops the claims that fail.'
export const RULE_NOTE = 'Counted over the first run of every case in the new suites. A shorter bar is better for false claims. A longer bar is better for signals found.'
