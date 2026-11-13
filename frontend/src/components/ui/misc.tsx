import * as TooltipPrimitive from '@radix-ui/react-tooltip'
import { motion } from 'motion/react'
import type { HTMLAttributes, ReactNode } from 'react'
import { cn } from '../../lib/utils'

export function Badge({ className, ...props }: HTMLAttributes<HTMLSpanElement>) {
  return <span className={cn('inline-flex items-center gap-1.5 rounded-full border border-border px-2 py-0.5 text-[11.5px] font-medium text-muted-foreground', className)} {...props} />
}

export function Kbd({ className, ...props }: HTMLAttributes<HTMLElement>) {
  return <kbd className={cn('num inline-flex h-5 min-w-5 items-center justify-center rounded-sm border border-border-strong bg-raise px-1.5 text-[11px] text-muted-foreground', className)} {...props} />
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn('skeleton', className)} aria-hidden="true" />
}

export const TooltipProvider = TooltipPrimitive.Provider
export function Tip({ children, text }: { children: ReactNode; text: ReactNode }) {
  return (
    <TooltipPrimitive.Root delayDuration={120}>
      <TooltipPrimitive.Trigger asChild>{children}</TooltipPrimitive.Trigger>
      <TooltipPrimitive.Portal>
        <TooltipPrimitive.Content sideOffset={6} className="z-50 max-w-72 rounded-md border border-border-strong bg-raise px-3 py-2 text-[12.5px] leading-snug text-foreground shadow-xl">
          {text}
        </TooltipPrimitive.Content>
      </TooltipPrimitive.Portal>
    </TooltipPrimitive.Root>
  )
}

// A row of choices where the highlight slides from one choice to the next.
export function Segmented<T extends string>({ value, onChange, options, id }: { value: T; onChange: (v: T) => void; options: { value: T; label: string }[]; id: string }) {
  return (
    <div role="tablist" className="inline-flex rounded-md border border-border bg-background p-0.5">
      {options.map((o) => (
        <button key={o.value} role="tab" type="button" aria-selected={o.value === value} onClick={() => onChange(o.value)}
          className={cn('relative h-7 cursor-pointer rounded-sm px-3 text-[13px] font-medium transition-colors', o.value === value ? 'text-foreground' : 'text-muted-foreground hover:text-foreground')}>
          {o.value === value && <motion.span layoutId={`seg-${id}`} className="absolute inset-0 rounded-sm border border-border-strong bg-raise" transition={{ type: 'spring', stiffness: 480, damping: 38 }} />}
          <span className="relative">{o.label}</span>
        </button>
      ))}
    </div>
  )
}

// A switch with a sliding thumb.
export function Toggle({ checked, onChange, label }: { checked: boolean; onChange: (v: boolean) => void; label: string }) {
  return (
    <button type="button" role="switch" aria-checked={checked} onClick={() => onChange(!checked)} className="inline-flex cursor-pointer items-center gap-2.5 text-[13px] text-muted-foreground hover:text-foreground">
      <span className={cn('flex h-5 w-9 items-center rounded-full border p-0.5 transition-colors', checked ? 'justify-end border-brand bg-[color-mix(in_srgb,var(--brand)_30%,transparent)]' : 'justify-start border-border-strong bg-background')}>
        <motion.span layout className={cn('block h-3.5 w-3.5 rounded-full', checked ? 'bg-brand' : 'bg-faint')} transition={{ type: 'spring', stiffness: 600, damping: 36 }} />
      </span>
      {label}
    </button>
  )
}
