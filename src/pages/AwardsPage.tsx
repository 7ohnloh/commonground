import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useData } from '../lib/data'
import { DIMENSIONS, DIM_LABEL } from '../lib/dimensions'
import type { DimensionKey } from '../lib/types'
import { Card, pct } from '../components/ui'
import { PairedBars } from '../components/PairedBars'
import { QuoteList } from '../components/QuoteList'

/**
 * Award trends are built from the EXPERT data: every award comes with a jury
 * citation, and the citation goes through the same filter + classify steps as
 * every other comment. So we can ask what juries value, how that changes over
 * time, and whether it matches what the public says about the same buildings.
 */
export default function AwardsPage() {
  const { awards, mentions, buildings, byId, summary } = useData()
  const [focus, setFocus] = useState<DimensionKey | null>(null)
  const trend = summary.award_trend

  // Early vs recent: average share in the first and last 4 years
  const change = useMemo(() => {
    const first = trend.slice(0, 4), last = trend.slice(-4)
    const avg = (rows: typeof trend, k: DimensionKey) => rows.reduce((s, r) => s + r[k], 0) / Math.max(1, rows.length)
    return Object.fromEntries(DIMENSIONS.map((d) => [d.key, { from: avg(first, d.key), to: avg(last, d.key) }])) as Record<DimensionKey, { from: number; to: number }>
  }, [trend])
  const yMax = Math.min(1, Math.ceil(Math.max(...trend.flatMap((r) => DIMENSIONS.map((d) => r[d.key]))) * 10) / 10)

  // Juries vs public, on awarded buildings only
  const awarded = new Set(awards.map((a) => a.building_id))
  const juryVsPublic = useMemo(() => {
    const cites = mentions.filter((m) => m.award_id && m.filter.status === 'kept')
    const pub = mentions.filter((m) => m.group === 'public' && m.filter.status === 'kept' && awarded.has(m.building_id))
    const share = (ms: typeof mentions, k: DimensionKey) => ms.filter((m) => m.tags.some((t) => t.dimension === k)).length / Math.max(1, ms.length)
    return DIMENSIONS.map((d) => ({ key: d.key, label: d.label, publicShare: share(pub, d.key), expertShare: share(cites, d.key) }))
  }, [mentions]) // eslint-disable-line react-hooks/exhaustive-deps

  // Where do awards go? Share of awards vs share of public voices, by building type
  const byType = useMemo(() => {
    const totalPublic = buildings.reduce((s, b) => s + summary.buildings[b.id].public_total, 0)
    const types = [...new Set(buildings.map((b) => b.type))]
    return types
      .map((t) => {
        const bs = buildings.filter((b) => b.type === t)
        return {
          key: t, label: t,
          expertShare: awards.filter((a) => byId[a.building_id]?.type === t).length / Math.max(1, awards.length),
          publicShare: bs.reduce((s, b) => s + summary.buildings[b.id].public_total, 0) / Math.max(1, totalPublic),
        }
      })
      .sort((a, b) => a.label.localeCompare(b.label))
  }, [awards, buildings, byId, summary])

  const focusCitations = focus
    ? mentions.filter((m) => m.award_id && m.tags.some((t) => t.dimension === focus)).sort((a, b) => b.date.localeCompare(a.date))
    : []

  const years = trend.length ? `${trend[0].year}–${trend[trend.length - 1].year}` : ''

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 space-y-5">
      <div>
        <h1 className="text-2xl font-semibold">Award trends</h1>
        <p className="text-ink-2 mt-1 max-w-3xl">
          Every award comes with a jury citation. Citations go through the same pipeline as all expert text, so each one is
          tagged with the 10 values. This shows what juries reward, how that changes over time, and whether it matches what
          the public says.
        </p>
        <p className="text-sm text-muted mt-1">{awards.length} awards · {trend.reduce((s, r) => s + r.citations, 0)} citations · {years}</p>
      </div>

      <Card
        title="What juries value over time"
        subtitle="Share of award citations that mention each value, per year. Same scale on every chart. Click one to read the citations."
      >
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          {DIMENSIONS.map((d) => {
            const c = change[d.key]
            const delta = c.to - c.from
            const active = focus === d.key
            return (
              <button
                key={d.key}
                onClick={() => setFocus(active ? null : d.key)}
                aria-pressed={active}
                className={`text-left rounded-lg border p-2.5 ${active ? 'border-ink bg-page' : 'border-line hover:border-ink-2'}`}
              >
                <div className="text-sm font-medium leading-tight min-h-[2.5em]">{d.label}</div>
                <div className="text-xs text-ink-2 tabnum">
                  {pct(c.from)} → {pct(c.to)}{' '}
                  <span className={Math.abs(delta) < 0.05 ? 'text-muted' : 'text-ink'}>
                    ({delta >= 0 ? '+' : '−'}{Math.round(Math.abs(delta) * 100)} pts)
                  </span>
                </div>
                <div className="h-20 mt-1">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={trend} margin={{ top: 4, right: 2, bottom: 0, left: 2 }}>
                      <XAxis dataKey="year" hide />
                      <YAxis domain={[0, yMax]} hide />
                      <Tooltip
                        cursor={{ stroke: 'var(--axis)' }}
                        contentStyle={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 8, fontSize: 12 }}
                        labelStyle={{ color: 'var(--ink-2)' }}
                        formatter={(v) => [pct(Number(v)), 'of citations']}
                      />
                      <Area type="monotone" dataKey={d.key} stroke="var(--expert)" strokeWidth={2} fill="var(--expert)" fillOpacity={0.1} dot={false} isAnimationActive={false} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </button>
            )
          })}
        </div>
        <p className="text-xs text-muted mt-3">Change compares the average of the first four years with the last four.</p>

        {focus && (
          <div className="mt-5 border-t border-line pt-4">
            <h3 className="font-medium">Citations mentioning {DIM_LABEL[focus]} ({focusCitations.length})</h3>
            <div className="mt-3"><QuoteList key={focus} mentions={focusCitations} dim={focus} pageSize={5} /></div>
          </div>
        )}
      </Card>

      <div className="grid lg:grid-cols-2 gap-5">
        <Card
          title="Juries vs the public, on awarded buildings"
          subtitle="Orange: share of award citations that mention each value. Blue: share of public comments on the same buildings."
        >
          <PairedBars rows={juryVsPublic} expertLabel="Juries" />
        </Card>

        <Card
          title="Do awards go where people live?"
          subtitle="By building type. Orange: share of all awards. Blue: share of all public voices. Everyday places with many voices and few awards stand out."
        >
          <PairedBars rows={byType} expertLabel="Awards" />
        </Card>
      </div>

      <Card title="All awards" subtitle="Most recent first.">
        <div className="overflow-x-auto">
          <table className="w-full text-sm tabnum min-w-[560px]">
            <thead className="text-left text-ink-2">
              <tr><th className="py-1 font-normal">Year</th><th className="font-normal">Award</th><th className="font-normal">Category</th><th className="font-normal">Building</th><th className="font-normal">Values in citation</th></tr>
            </thead>
            <tbody>
              {[...awards].sort((a, b) => b.year - a.year).map((a) => {
                const cite = mentions.find((m) => m.award_id === a.id)
                return (
                  <tr key={a.id} className="border-t border-line align-top">
                    <td className="py-1.5">{a.year}</td>
                    <td>{a.award}</td>
                    <td>{a.category}</td>
                    <td><Link to={`/buildings/${a.building_id}`} className="underline underline-offset-2">{byId[a.building_id]?.name ?? a.building_id}</Link></td>
                    <td className="text-ink-2">{cite?.tags.map((t) => DIM_LABEL[t.dimension]).join(', ')}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
