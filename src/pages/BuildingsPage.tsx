import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useData } from '../lib/data'

export default function BuildingsPage() {
  const { buildings, summary } = useData()
  const types = [...new Set(buildings.map((b) => b.type))].sort()
  const [type, setType] = useState('')
  const [q, setQ] = useState('')
  // Alphabetical on purpose: CommonGround never ranks buildings
  const list = buildings
    .filter((b) => (!type || b.type === type) && (b.name + ' ' + b.aliases.join(' ')).toLowerCase().includes(q.toLowerCase()))
    .sort((a, b) => a.name.localeCompare(b.name))

  return (
    <div className="mx-auto max-w-7xl px-4 py-6">
      <h1 className="text-2xl font-semibold">Buildings</h1>
      <p className="text-ink-2 text-sm mt-1">Listed alphabetically. CommonGround does not rank or score buildings.</p>
      <div className="mt-4 flex flex-wrap gap-2">
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search by name"
          className="rounded-md border border-line bg-surface px-3 py-1.5 text-sm w-56" />
        <select value={type} onChange={(e) => setType(e.target.value)} className="rounded-md border border-line bg-surface px-2 py-1.5 text-sm">
          <option value="">All types</option>
          {types.map((t) => <option key={t}>{t}</option>)}
        </select>
      </div>
      <ul className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {list.map((b) => {
          const s = summary.buildings[b.id]
          return (
            <li key={b.id}>
              <Link to={`/buildings/${b.id}`} className="block rounded-xl border border-line bg-surface p-4 hover:border-ink-2">
                <div className="font-semibold">{b.name}</div>
                <div className="text-sm text-ink-2">{b.type} · {b.planning_area}</div>
                <div className="mt-3 flex gap-4 text-sm tabnum">
                  <span><strong>{s.public_total}</strong> <span className="text-ink-2">public</span></span>
                  <span><strong>{s.expert_total}</strong> <span className="text-ink-2">expert</span></span>
                  <span><strong>{s.award_count}</strong> <span className="text-ink-2">awards</span></span>
                </div>
                {s.thin && <div className="mt-2 text-xs text-muted">Thin evidence: fewer than {summary.thresholds.area_public_min} public voices</div>}
              </Link>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
