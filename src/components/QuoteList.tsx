import { useState } from 'react'
import type { DimensionKey, Mention } from '../lib/types'
import { DIM_LABEL, SOURCE_LABEL } from '../lib/dimensions'
import { GroupDot } from './ui'

/** Evidence behind every number: the comments themselves, with the
 *  words that show the value highlighted. */
export function QuoteList({ mentions, dim, pageSize = 8 }: { mentions: Mention[]; dim?: DimensionKey | null; pageSize?: number }) {
  const [n, setN] = useState(pageSize)
  if (!mentions.length) return <p className="text-sm text-muted">No comments for this selection.</p>
  return (
    <div>
      <ul className="space-y-3">
        {mentions.slice(0, n).map((m) => (
          <li key={m.id} className="rounded-lg border border-line p-3">
            <p className="text-sm leading-relaxed">“{highlight(m, dim)}”</p>
            <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-2">
              <span className="flex items-center gap-1.5"><GroupDot group={m.group} />{m.group === 'public' ? 'Public' : 'Expert'}</span>
              <span>{SOURCE_LABEL[m.source] ?? m.source_name}</span>
              <span className="tabnum">{m.date}</span>
              {m.tags.map((t, i) => (
                <span key={i} className="rounded border border-line px-1.5">
                  {DIM_LABEL[t.dimension]} {t.polarity === '+' ? '＋' : '−'}
                </span>
              ))}
              {m.url && <a href={m.url} target="_blank" rel="noreferrer" className="underline">Source</a>}
              {m.sample && <span className="text-muted">Sample quote</span>}
            </div>
          </li>
        ))}
      </ul>
      {mentions.length > n && (
        <button className="mt-3 text-sm underline underline-offset-2" onClick={() => setN(n + pageSize)}>
          Show more ({mentions.length - n} left)
        </button>
      )}
    </div>
  )
}

function highlight(m: Mention, dim?: DimensionKey | null) {
  const words = m.tags.filter((t) => !dim || t.dimension === dim).map((t) => t.evidence).filter(Boolean)
  if (!words.length) return m.text
  const re = new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`, 'ig')
  return m.text.split(re).map((part, i) =>
    i % 2 ? <mark key={i} className="bg-transparent underline decoration-2 decoration-muted underline-offset-2 text-ink">{part}</mark> : part,
  )
}
