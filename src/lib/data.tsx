import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import type { Award, Building, Mention, Summary } from './types'

export interface Data {
  buildings: Building[]
  mentions: Mention[]
  awards: Award[]
  summary: Summary
  byId: Record<string, Building>
}

const Ctx = createContext<Data | null>(null)

async function get<T>(name: string): Promise<T> {
  const r = await fetch(`${import.meta.env.BASE_URL}data/${name}.json`)
  if (!r.ok) throw new Error(`Could not load data/${name}.json`)
  return r.json()
}

export function DataProvider({ children }: { children: ReactNode }) {
  const [data, setData] = useState<Data | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([get<Building[]>('buildings'), get<Mention[]>('mentions'), get<Award[]>('awards'), get<Summary>('summary')])
      .then(([buildings, mentions, awards, summary]) =>
        setData({ buildings, mentions, awards, summary, byId: Object.fromEntries(buildings.map((b) => [b.id, b])) }),
      )
      .catch((e) => setError(String(e.message ?? e)))
  }, [])

  if (error) return <p className="p-6 text-ink-2">{error}. Run <code>npm run data:sample</code> first.</p>
  if (!data) return <p className="p-6 text-muted">Loading data…</p>
  return <Ctx.Provider value={data}>{children}</Ctx.Provider>
}

export function useData() {
  const d = useContext(Ctx)
  if (!d) throw new Error('useData outside DataProvider')
  return d
}
