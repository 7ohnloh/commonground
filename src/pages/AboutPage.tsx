import { DIMENSIONS } from '../lib/dimensions'
import { useData } from '../lib/data'
import { Card } from '../components/ui'

export default function AboutPage() {
  const { summary } = useData()
  const t = summary.thresholds
  return (
    <div className="mx-auto max-w-4xl px-4 py-6 space-y-5">
      <div>
        <h1 className="text-2xl font-semibold">About CommonGround</h1>
        <p className="text-ink-2 mt-2">
          CommonGround collects what experts write and what the public says about buildings in Singapore, tags both
          against ten value dimensions, and shows where the two groups agree and where they differ. It supports the SIA
          Value Articulation Framework with two perspectives: the profession's and the people who use the buildings.
        </p>
      </div>

      <Card title="How to read it">
        <dl className="space-y-3 text-sm">
          <div><dt className="font-medium">Common ground</dt><dd className="text-ink-2">Both experts and the public mention the same value for the same building. This is the strongest evidence to cite.</dd></div>
          <div><dt className="font-medium">Gap</dt><dd className="text-ink-2">Only one group raises a value. Public-only values may be undocumented by the profession; expert-only values may go unnoticed by users.</dd></div>
          <div><dt className="font-medium">Thin evidence</dt><dd className="text-ink-2">Fewer than {t.value_public_min} public voices on a value, or fewer than {t.area_public_min} for a building or area. Shown faded and hatched, and treated as inconclusive.</dd></div>
        </dl>
      </Card>

      <Card title="The 10 value dimensions" subtitle="From our research into how SIA, EU and international juries and researchers define architectural value.">
        <ul className="grid sm:grid-cols-2 gap-3">
          {DIMENSIONS.map((d) => (
            <li key={d.key} className="rounded-lg border border-line p-3">
              <div className="font-medium text-sm">{d.label}</div>
              <p className="text-sm text-ink-2 mt-1">{d.definition}</p>
              <p className="text-xs text-muted mt-1">e.g. “{d.example}”</p>
            </li>
          ))}
        </ul>
      </Card>

      <Card title="Where the data comes from">
        <ul className="text-sm text-ink-2 space-y-1 list-disc pl-5">
          <li><strong className="text-ink">Public:</strong> Google Places and Tripadvisor APIs, YouTube comments.</li>
          <li><strong className="text-ink">Expert:</strong> SIA and President's Design Award citations, research papers.</li>
          <li><strong className="text-ink">Context:</strong> URA and HDB open data.</li>
          <li>Pipeline: scrape → filter (code, then AI, then a 5% human audit) → classify into the 10 values → count. Repeated monthly for new comments only.</li>
        </ul>
      </Card>

      <Card title="Ethics and limits">
        <ul className="text-sm text-ink-2 space-y-1 list-disc pl-5">
          <li>Counts mentions. Never scores or ranks buildings.</li>
          <li>Personal names are blanked (PDPA).</li>
          <li>Platform terms are respected.</li>
          <li>Removed comments are still counted and shown, with the reason.</li>
          <li>Known bias: online voices skew towards tourists and busy places.</li>
        </ul>
      </Card>
    </div>
  )
}
