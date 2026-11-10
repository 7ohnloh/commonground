import type { ReactNode } from 'react'
import type { DimStatus } from '../lib/types'

export function Card({ title, subtitle, children, className = '' }: { title?: string; subtitle?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-xl border border-line bg-surface p-4 sm:p-5 ${className}`}>
      {title && <h2 className="font-semibold">{title}</h2>}
      {subtitle && <p className="text-sm text-ink-2 mt-0.5">{subtitle}</p>}
      <div className={title || subtitle ? 'mt-4' : ''}>{children}</div>
    </section>
  )
}

export function Stat({ label, value, note }: { label: string; value: ReactNode; note?: string }) {
  return (
    <div className="rounded-xl border border-line bg-surface p-4">
      <div className="text-sm text-ink-2">{label}</div>
      <div className="text-2xl font-semibold mt-1">{value}</div>
      {note && <div className="text-xs text-muted mt-1">{note}</div>}
    </div>
  )
}

export function GroupDot({ group }: { group: 'public' | 'expert' }) {
  return <span className={`inline-block size-2.5 rounded-full ${group === 'public' ? 'bg-public' : 'bg-expert'}`} aria-hidden />
}

export function Legend({ publicLabel = 'Public', expertLabel = 'Experts' }: { publicLabel?: string; expertLabel?: string }) {
  return (
    <div className="flex gap-4 text-sm text-ink-2">
      <span className="flex items-center gap-1.5"><GroupDot group="public" /> {publicLabel}</span>
      <span className="flex items-center gap-1.5"><GroupDot group="expert" /> {expertLabel}</span>
    </div>
  )
}

const STATUS: Record<DimStatus, { label: string; cls: string }> = {
  common: { label: 'Common ground', cls: 'border-ink-2 text-ink font-medium' },
  public_only: { label: 'Gap: public only', cls: 'border-public text-ink-2' },
  expert_only: { label: 'Gap: experts only', cls: 'border-expert text-ink-2' },
  none: { label: 'Not mentioned', cls: 'border-line text-muted' },
}

export function StatusBadge({ status, thin }: { status: DimStatus; thin?: boolean }) {
  const s = STATUS[status]
  return (
    <span className="inline-flex items-center gap-1 flex-wrap">
      <span className={`text-xs rounded-full border px-2 py-0.5 whitespace-nowrap ${s.cls}`}>{s.label}</span>
      {thin && status !== 'none' && <span className="text-xs rounded-full border border-dashed border-muted px-2 py-0.5 text-muted whitespace-nowrap">Thin evidence</span>}
    </span>
  )
}

export const pct = (x: number) => `${Math.round(x * 100)}%`
