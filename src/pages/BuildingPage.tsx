import { useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useData } from '../lib/data'
import { DIMENSIONS, DIM_LABEL, REMOVED_LABEL, SOURCE_LABEL } from '../lib/dimensions'
import type { DimensionKey, Group } from '../lib/types'
import { Card, Stat, pct } from '../components/ui'
import { PairedBars } from '../components/PairedBars'
import { QuoteList } from '../components/QuoteList'

export default function BuildingPage() {
  const { id = '' } = useParams()
  const { byId, buildings, mentions, awards, summary } = useData()
  const b = byId[id]
  const [dim, setDim] = useState<DimensionKey | null>(null)
  const [group, setGroup] = useState<Group | 'all'>('all')
  const [polarity, setPolarity] = useState<'all' | '+' | '-'>('all')

  const mine = useMemo(() => mentions.filter((m) => m.building_id === id), [mentions, id])
  const similar = useMemo(() => (b ? findSimilar(id) : []), [id]) // eslint-disable-line react-hooks/exhaustive-deps

  if (!b) return <p className="p-6">Building not found. <Link to="/buildings" className="underline">Back to list</Link></p>

  const s = summary.buildings[id]
  const myAwards = awards.filter((a) => a.building_id === id).sort((a, c) => c.year - a.year)
  const sources = countBy(mine.filter((m) => m.filter.status === 'kept'), (m) => m.source)

  const kept = mine
    .filter((m) => m.filter.status === 'kept')
    .filter((m) => group === 'all' || m.group === group)
    .filter((m) => !dim || m.tags.some((t) => t.dimension === dim && (polarity === 'all' || t.polarity === polarity)))
    .sort((a, c) => (c.usefulness ?? 0) - (a.usefulness ?? 0) || c.date.localeCompare(a.date))
  const removed = mine.filter((m) => m.filter.status === 'removed')

  const rows = DIMENSIONS.map((d) => {
    const c = s.dims[d.key]
    return {
      key: d.key, label: d.label,
      publicShare: c.public.share, expertShare: c.expert.share,
      publicCount: c.public.total, expertCount: c.expert.total,
      status: c.status, thin: c.thin,
    }
  })
  const selCell = dim ? s.dims[dim] : null

  function findSimilar(target: string) {
    // "Buildings like this": closest public value profile (cosine similarity)
    const vec = (bid: string) => DIMENSIONS.map((d) => summary.buildings[bid].dims[d.key].public.share)
    const t = vec(target)
    const cos = (a: number[], c: number[]) => {
      const dot = a.reduce((x, v, i) => x + v * c[i], 0)
      const n = Math.hypot(...a) * Math.hypot(...c)
      return n ? dot / n : 0
    }
    return buildings
      .filter((o) => o.id !== target)
      .map((o) => ({ b: o, score: cos(t, vec(o.id)) }))
      .sort((x, y) => y.score - x.score)
      .slice(0, 3)
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 space-y-5">
      <div>
        <Link to="/buildings" className="text-sm text-ink-2 hover:text-ink">← All buildings</Link>
        <h1 className="text-2xl sm:text-3xl font-semibold mt-1">{b.name}</h1>
        <p className="text-ink-2">{b.type} · {b.planning_area}{b.year_completed ? ` · completed ${b.year_completed}` : ''}</p>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <Stat label="Public voices" value={s.public_total} note={s.thin ? `Thin evidence (under ${summary.thresholds.area_public_min})` : undefined} />
        <Stat label="Expert sources" value={s.expert_total} />
        <Stat label="Comments filtered out" value={s.removed} note="Still counted and shown below" />
        <Stat label="Awards on record" value={s.award_count} />
      </div>

      <div className="grid lg:grid-cols-3 gap-5">
        {/* Context card */}
        <Card title="Context" className="lg:col-span-1">
          <dl className="text-sm space-y-2.5">
            <Row k="Where" v={`${b.planning_area} planning area`} />
            <Row k="What" v={b.type} />
            <Row k="When" v={b.year_completed ? String(b.year_completed) : 'To be filled'} />
            <Row k="Architect" v={b.architect ?? 'To be filled from SIA / URA sources'} />
            {b.aliases.length > 0 && <Row k="Also called" v={b.aliases.join(', ')} />}
            <Row k="Sources" v={Object.entries(sources).map(([k, n]) => `${SOURCE_LABEL[k] ?? k} (${n})`).join(', ') || 'None yet'} />
          </dl>
          {myAwards.length > 0 && (
            <div className="mt-4">
              <div className="text-sm text-ink-2">Awards</div>
              <ul className="mt-1 text-sm space-y-1">
                {myAwards.map((a) => <li key={a.id}><span className="tabnum">{a.year}</span> · {a.award}, {a.category}</li>)}
              </ul>
            </div>
          )}
          <div className="mt-4">
            <div className="text-sm text-ink-2">Buildings like this</div>
            <ul className="mt-1 text-sm space-y-1">
              {similar.map(({ b: o }) => (
                <li key={o.id}><Link to={`/buildings/${o.id}`} className="underline underline-offset-2">{o.name}</Link> <span className="text-muted">· {o.type}</span></li>
              ))}
            </ul>
            <p className="text-xs text-muted mt-1">Closest public value profile.</p>
          </div>
        </Card>

        {/* Value fingerprint */}
        <Card
          title="Value fingerprint"
          subtitle="Share of each group's comments that mention a value. Click a value to see the quotes behind it."
          className="lg:col-span-2"
        >
          <PairedBars rows={rows} selected={dim} onSelect={(k) => setDim(dim === k ? null : (k as DimensionKey))} />
        </Card>
      </div>

      {/* Evidence */}
      <Card
        title={dim ? `Evidence: ${DIM_LABEL[dim]}` : 'Evidence: all comments'}
        subtitle={selCell ? (
          <>Public: {selCell.public.pos} good · {selCell.public.neg} bad ({pct(selCell.public.share)} of comments). Experts: {selCell.expert.total} mention{selCell.expert.total === 1 ? '' : 's'}.</>
        ) : 'Most specific comments first.'}
      >
        <div className="flex flex-wrap gap-2 mb-4 text-sm">
          <Seg value={group} set={setGroup} opts={[['all', 'Everyone'], ['public', 'Public'], ['expert', 'Experts']]} />
          {dim && <Seg value={polarity} set={setPolarity} opts={[['all', 'Good and bad'], ['+', 'Good'], ['-', 'Bad']]} />}
          {dim && <button onClick={() => setDim(null)} className="text-ink-2 underline underline-offset-2 px-2">Clear value</button>}
        </div>
        <QuoteList key={`${dim}-${group}-${polarity}`} mentions={kept} dim={dim} />
      </Card>

      <Card title={`Filtered out (${removed.length})`} subtitle="Removed comments are not hidden. They are listed here with the reason.">
        <div className="flex flex-wrap gap-2 text-sm">
          {Object.entries(s.removed_by_reason).map(([r, n]) => (
            <span key={r} className="rounded-full border border-line px-2.5 py-0.5">{REMOVED_LABEL[r] ?? r}: {n}</span>
          ))}
        </div>
        <details className="mt-3 text-sm">
          <summary className="cursor-pointer text-ink-2">Show removed comments</summary>
          <ul className="mt-2 space-y-1">
            {removed.map((m) => <li key={m.id} className="text-ink-2">“{m.text}” <span className="text-muted">· {REMOVED_LABEL[m.filter.reason ?? 'other']}</span></li>)}
          </ul>
        </details>
      </Card>
    </div>
  )
}

function Row({ k, v }: { k: string; v: string }) {
  return <div className="grid grid-cols-[5.5rem_1fr] gap-2"><dt className="text-ink-2">{k}</dt><dd>{v}</dd></div>
}

function Seg<T extends string>({ value, set, opts }: { value: T; set: (v: T) => void; opts: [T, string][] }) {
  return (
    <div className="inline-flex rounded-md border border-line overflow-hidden">
      {opts.map(([v, l]) => (
        <button key={v} onClick={() => set(v)} className={`px-3 py-1 ${value === v ? 'bg-page font-medium' : 'text-ink-2'}`}>{l}</button>
      ))}
    </div>
  )
}

function countBy<T>(xs: T[], f: (x: T) => string) {
  const out: Record<string, number> = {}
  for (const x of xs) out[f(x)] = (out[f(x)] ?? 0) + 1
  return out
}
