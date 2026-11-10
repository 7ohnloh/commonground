import { useState } from 'react'
import type { DimStatus } from '../lib/types'
import { Legend, StatusBadge, pct } from './ui'

export interface PairedRow {
  key: string
  label: string
  publicShare: number
  expertShare: number
  publicCount?: number
  expertCount?: number
  status?: DimStatus
  thin?: boolean
}

/** Public vs expert attention per value: one row per dimension, two thin bars.
 *  Used for the value fingerprint and the jury-vs-public comparison. */
export function PairedBars({
  rows,
  selected,
  onSelect,
  publicLabel = 'Public',
  expertLabel = 'Experts',
}: {
  rows: PairedRow[]
  selected?: string | null
  onSelect?: (key: string) => void
  publicLabel?: string
  expertLabel?: string
}) {
  const [showTable, setShowTable] = useState(false)
  const max = Math.max(0.05, ...rows.flatMap((r) => [r.publicShare, r.expertShare]))

  return (
    <div>
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <Legend publicLabel={publicLabel} expertLabel={expertLabel} />
        <button className="text-xs text-ink-2 underline underline-offset-2" onClick={() => setShowTable((v) => !v)}>
          {showTable ? 'Show chart' : 'Show as table'}
        </button>
      </div>

      {showTable ? (
        <table className="mt-3 w-full text-sm tabnum">
          <thead className="text-left text-ink-2">
            <tr><th className="py-1 font-normal">Value</th><th className="font-normal">{publicLabel}</th><th className="font-normal">{expertLabel}</th>{rows[0]?.status && <th className="font-normal">Status</th>}</tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.key} className="border-t border-line">
                <td className="py-1.5">{r.label}</td>
                <td>{pct(r.publicShare)}{r.publicCount != null && ` (${r.publicCount})`}</td>
                <td>{pct(r.expertShare)}{r.expertCount != null && ` (${r.expertCount})`}</td>
                {r.status && <td><StatusBadge status={r.status} thin={r.thin} /></td>}
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <ul className="mt-3 divide-y divide-line">
          {rows.map((r) => {
            const active = selected === r.key
            const Wrapper = onSelect ? 'button' : 'div'
            return (
              <li key={r.key}>
                <Wrapper
                  {...(onSelect ? { onClick: () => onSelect(r.key), 'aria-pressed': active } : {})}
                  className={`w-full text-left grid grid-cols-[9rem_1fr] sm:grid-cols-[11rem_1fr_auto] items-center gap-x-3 gap-y-1 py-2 px-2 -mx-2 rounded-md ${onSelect ? 'hover:bg-page' : ''} ${active ? 'bg-page ring-1 ring-ink-2' : ''}`}
                >
                  <span className="text-sm">{r.label}</span>
                  <span className="space-y-1" title={`${publicLabel} ${pct(r.publicShare)} · ${expertLabel} ${pct(r.expertShare)}`}>
                    <Bar value={r.publicShare} max={max} cls="bg-public" thin={r.thin} label={pct(r.publicShare)} />
                    <Bar value={r.expertShare} max={max} cls="bg-expert" label={pct(r.expertShare)} />
                  </span>
                  {r.status && (
                    <span className="col-start-2 sm:col-start-3"><StatusBadge status={r.status} thin={r.thin} /></span>
                  )}
                </Wrapper>
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}

function Bar({ value, max, cls, thin, label }: { value: number; max: number; cls: string; thin?: boolean; label: string }) {
  const w = `${(value / max) * 85}%`
  return (
    <span className="flex items-center gap-2 h-2.5">
      <span className="relative h-2.5 rounded-r-[4px]" style={{ width: value > 0 ? w : '2px' }}>
        <span className={`absolute inset-0 rounded-r-[4px] ${cls} ${thin ? 'opacity-40' : ''}`} />
        {thin && <span className="absolute inset-0 rounded-r-[4px] hatched" />}
      </span>
      <span className="text-[11px] text-ink-2 tabnum">{label}</span>
    </span>
  )
}
