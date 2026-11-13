import { ArrowRight } from 'lucide-react'
import { Logo, Appear } from './components/shared'
import { go, useRoute } from './lib/router'
import Briefing from './variants/Briefing'
import Console from './variants/Console'
import Workspace from './variants/Workspace'

const EXAMPLES = [
  { id: 'workspace', n: '1', name: 'Workspace', fonts: 'Inter, JetBrains Mono', line: 'The console as an application: a side bar that folds away, a search box that jumps to any screen or run, four headline numbers, and cards.', points: ['Side bar with a sliding highlight', 'Cmd+K to jump anywhere', 'Numbers count up, bars grow'] },
  { id: 'console', n: '2', name: 'Console', fonts: 'Geist, Geist Mono', line: 'The framed console you have now, rebuilt in React: the cut corners, the numbered menu and the arrow keys, with a highlight that glides from line to line.', points: ['Arrow keys and number keys', 'The cursor glides between lines', 'One table with three bars per approach'] },
  { id: 'briefing', n: '3', name: 'Briefing', fonts: 'IBM Plex Sans, IBM Plex Mono', line: 'A report-style dashboard with the menu across the top. It opens on the headline comparison between two approaches, then the numbers and the runs.', points: ['Tabs across the top', 'Free agent beside the pipeline', 'A matrix of every count'] },
]

function Gallery() {
  return (
    <div data-variant="workspace" className="scroll h-full overflow-auto bg-page text-foreground">
      <div className="mx-auto max-w-[1100px] px-6 py-14">
        <div className="flex items-center gap-3"><Logo size={30} /><span className="text-[14px] font-semibold tracking-[0.1em] uppercase">Honest Alpha</span></div>
        <h1 className="m-0 mt-8 text-[30px] font-semibold tracking-[-0.02em]">Three React examples of the console</h1>
        <p className="m-0 mt-3 max-w-[74ch] text-[15px] text-muted-foreground">Each one is the same Home and Benchmark screens, reading the same live numbers from this server. They differ in layout, type and how you move around. Runs, Your data, Test counts and Search transcripts open in the current console.</p>
        <div className="mt-10 grid grid-cols-3 gap-5 max-lg:grid-cols-1">
          {EXAMPLES.map((e, i) => (
            <Appear key={e.id} delay={0.06 * i}>
              <button type="button" data-variant={e.id} onClick={() => go(e.id)} className="group flex h-full w-full cursor-pointer flex-col rounded-xl border border-border bg-background p-6 text-left text-foreground transition-colors hover:border-border-strong" style={{ fontFamily: 'var(--ha-sans)' }}>
                <span className="num text-[12px] text-faint">Example {e.n}</span>
                <span className="mt-1 text-[20px] font-semibold tracking-[-0.01em]">{e.name}</span>
                <span className="mt-3 text-[13.5px] leading-relaxed text-muted-foreground">{e.line}</span>
                <ul className="m-0 mt-4 flex list-none flex-col gap-1.5 p-0 text-[13px] text-muted-foreground">
                  {e.points.map((p) => <li key={p} className="flex items-center gap-2"><span className="h-1 w-1 rounded-full bg-brand" />{p}</li>)}
                </ul>
                <span className="num mt-5 text-[11.5px] text-faint">{e.fonts}</span>
                <span className="mt-5 inline-flex h-9 items-center justify-between rounded-md bg-primary px-4 text-[13.5px] font-medium text-primary-foreground transition-colors group-hover:bg-primary-hover">Open {e.name} <ArrowRight size={15} /></span>
              </button>
            </Appear>
          ))}
        </div>
        <p className="m-0 mt-10 text-[13px] text-faint">The current console is at <a className="text-brand" href="/console.html">/console.html</a>.</p>
      </div>
    </div>
  )
}

export default function App() {
  const [variant, sub] = useRoute()
  const page = sub === 'benchmark' ? 'benchmark' : 'home'
  if (variant === 'workspace') return <Workspace page={page} />
  if (variant === 'console') return <Console page={page} />
  if (variant === 'briefing') return <Briefing page={page} />
  return <Gallery />
}
