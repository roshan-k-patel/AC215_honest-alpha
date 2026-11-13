import { Command } from 'cmdk'
import { BarChart3, ExternalLink, Home, LayoutGrid, ListTree } from 'lucide-react'
import { useEffect, useState } from 'react'
import { recentRuns, type Benchmark } from '../lib/api'
import { consoleLink, go } from '../lib/router'
import { modelName } from '../lib/utils'

// Press Cmd+K or Ctrl+K anywhere, or the search button, to jump to a screen or to a recent suite run.
export function CommandPalette({ variant, bench, open, setOpen }: { variant: string; bench: Benchmark | null; open: boolean; setOpen: (v: boolean) => void }) {
  const [query, setQuery] = useState('')
  useEffect(() => {
    const on = (e: KeyboardEvent) => { if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); setOpen(!open) } }
    window.addEventListener('keydown', on)
    return () => window.removeEventListener('keydown', on)
  }, [open, setOpen])
  const run = (fn: () => void) => { setOpen(false); setQuery(''); fn() }
  const there = (hash: string) => () => { window.location.href = consoleLink(hash) }
  return (
    <Command.Dialog open={open} onOpenChange={setOpen} label="Go to a screen or a suite run">
      <Command.Input value={query} onValueChange={setQuery} placeholder="Go to a screen or a suite run…" />
      <Command.List>
        <Command.Empty>Nothing matches.</Command.Empty>
        <Command.Group heading="Screens">
          <Command.Item onSelect={() => run(() => go(variant))}><Home size={15} /> Home</Command.Item>
          <Command.Item onSelect={() => run(() => go(`${variant}/benchmark`))}><BarChart3 size={15} /> Benchmark</Command.Item>
          <Command.Item onSelect={() => run(there('runs'))}><ListTree size={15} /> Runs <ExternalLink size={12} className="ml-auto text-faint" /></Command.Item>
          <Command.Item onSelect={() => run(there('data'))}><ListTree size={15} /> Your data <ExternalLink size={12} className="ml-auto text-faint" /></Command.Item>
          <Command.Item onSelect={() => run(there('ask'))}><ListTree size={15} /> Search transcripts <ExternalLink size={12} className="ml-auto text-faint" /></Command.Item>
        </Command.Group>
        <Command.Group heading="Recent suite runs">
          {recentRuns(bench).map((r) => (
            <Command.Item key={r.evalId} value={`${r.approach} ${modelName(r.model)} ${r.suite} ${r.evalId}`} onSelect={() => run(there(`suite/${r.evalId}`))}>
              <span className="truncate">{r.approach} · {modelName(r.model)}</span><span className="num ml-auto shrink-0 text-[12px] text-faint">{r.suite}</span>
            </Command.Item>
          ))}
        </Command.Group>
        <Command.Group heading="Examples">
          <Command.Item onSelect={() => run(() => go(''))}><LayoutGrid size={15} /> All three examples</Command.Item>
        </Command.Group>
      </Command.List>
    </Command.Dialog>
  )
}
