import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import Map, { Layer, NavigationControl, Popup, Source, type MapLayerMouseEvent } from 'react-map-gl/maplibre'
import type { StyleSpecification } from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { useData } from '../lib/data'
import { DIMENSIONS, DIM_LABEL } from '../lib/dimensions'
import type { DimensionKey } from '../lib/types'
import { StatusBadge, pct } from '../components/ui'

type Lens = 'signature' | 'gap' | 'coverage' | 'recognition'

const LENSES: { key: Lens; label: string; question: string }[] = [
  { key: 'signature', label: 'Value signature', question: 'Which places carry which values?' },
  { key: 'gap', label: 'Gap', question: 'Where do experts and the public differ?' },
  { key: 'coverage', label: 'Coverage', question: 'Where is the evidence thin?' },
  { key: 'recognition', label: 'Recognition', question: 'Do design awards go where people live?' },
]

const dark = typeof window !== 'undefined' && window.matchMedia?.('(prefers-color-scheme: dark)').matches

// OneMap: Singapore Land Authority's free basemap
const MAP_STYLE: StyleSpecification = {
  version: 8,
  sources: {
    onemap: {
      type: 'raster',
      tiles: [`https://www.onemap.gov.sg/maps/tiles/${dark ? 'Night' : 'Grey'}/{z}/{x}/{y}.png`],
      tileSize: 256,
      attribution: '<a href="https://www.onemap.gov.sg/" target="_blank">OneMap</a> © contributors | <a href="https://www.sla.gov.sg/" target="_blank">Singapore Land Authority</a>',
    },
  },
  layers: [{ id: 'base', type: 'raster', source: 'onemap', paint: dark ? { 'raster-saturation': -1, 'raster-brightness-max': 0.55 } : { 'raster-saturation': -0.3 } }],
}

// Sequential blue ramp, diverging blue <-> orange with a gray midpoint
const BLUE = ['#cde2fb', '#86b6ef', '#3987e5', '#1c5cab', '#0d366b']
const DIVERGE = { public: '#1c5cab', publicSoft: '#86b6ef', mid: dark ? '#383835' : '#d9d8d2', expertSoft: '#f4a582', expert: '#c4461a' }
const EXPERT = dark ? '#d95926' : '#eb6834'

export default function MapPage() {
  const { buildings, summary } = useData()
  const [lens, setLens] = useState<Lens>('signature')
  const [dim, setDim] = useState<DimensionKey>('wellbeing')
  const [selected, setSelected] = useState<string | null>(null)
  const [hover, setHover] = useState<{ id: string; lng: number; lat: number } | null>(null)

  // One feature per building with every value a lens might need
  const geojson = useMemo(() => ({
    type: 'FeatureCollection' as const,
    features: buildings.map((b) => {
      const s = summary.buildings[b.id]
      const c = s.dims[dim]
      return {
        type: 'Feature' as const,
        geometry: { type: 'Point' as const, coordinates: [b.lng, b.lat] },
        properties: {
          id: b.id,
          name: b.name,
          publicTotal: s.public_total,
          dimCount: c.public.total,
          dimShare: c.public.share,
          gap: c.status === 'none' ? 0 : c.public.share - c.expert.share,
          hasDim: c.status !== 'none' ? 1 : 0,
          thin: lens === 'coverage' ? (s.thin ? 1 : 0) : c.thin ? 1 : 0,
          awards: s.award_count,
        },
      }
    }),
  }), [buildings, summary, dim, lens])

  const maxPublic = Math.max(...buildings.map((b) => summary.buildings[b.id].public_total))
  const lensInfo = LENSES.find((l) => l.key === lens)!

  const heatWeight: unknown =
    lens === 'signature' ? ['get', 'dimCount'] : ['get', 'publicTotal']
  const heatMax = lens === 'signature' ? 20 : maxPublic

  const circleColor: unknown =
    lens === 'signature'
      ? ['interpolate', ['linear'], ['get', 'dimShare'], 0, BLUE[0], 0.15, BLUE[1], 0.3, BLUE[2], 0.45, BLUE[3], 0.6, BLUE[4]]
      : lens === 'gap'
        ? ['case', ['==', ['get', 'hasDim'], 0], DIVERGE.mid,
            ['interpolate', ['linear'], ['get', 'gap'], -0.4, DIVERGE.expert, -0.15, DIVERGE.expertSoft, 0, DIVERGE.mid, 0.15, DIVERGE.publicSoft, 0.4, DIVERGE.public]]
        : lens === 'coverage'
          ? ['interpolate', ['linear'], ['get', 'publicTotal'], 0, BLUE[1], maxPublic, BLUE[4]]
          : ['case', ['>', ['get', 'awards'], 0], EXPERT, dark ? '#898781' : '#b5b3ab']

  const circleRadius: unknown =
    lens === 'coverage'
      ? ['interpolate', ['linear'], ['get', 'publicTotal'], 0, 5, maxPublic, 16]
      : lens === 'recognition'
        ? ['interpolate', ['linear'], ['get', 'awards'], 0, 5, 5, 15]
        : ['interpolate', ['linear'], ['zoom'], 10, 8, 15, 13]

  const onMove = (e: MapLayerMouseEvent) => {
    const f = e.features?.[0]
    if (f) setHover({ id: f.properties.id, lng: e.lngLat.lng, lat: e.lngLat.lat })
    else setHover(null)
  }

  const sel = selected ? buildings.find((b) => b.id === selected) : null
  const hb = hover ? buildings.find((b) => b.id === hover.id) : null

  return (
    <div className="flex flex-col lg:flex-row lg:h-[calc(100vh-56px-36px)]">
      {/* Controls */}
      <aside className="lg:w-80 shrink-0 border-b lg:border-b-0 lg:border-r border-line bg-surface p-4 overflow-y-auto">
        <div className="grid grid-cols-2 gap-1.5" role="tablist">
          {LENSES.map((l) => (
            <button
              key={l.key}
              role="tab"
              aria-selected={lens === l.key}
              onClick={() => setLens(l.key)}
              className={`text-sm rounded-md px-2 py-2 border ${lens === l.key ? 'border-ink bg-page font-medium' : 'border-line text-ink-2 hover:text-ink'}`}
            >
              {l.label}
            </button>
          ))}
        </div>
        <p className="mt-3 text-sm font-medium">{lensInfo.question}</p>

        {(lens === 'signature' || lens === 'gap') && (
          <label className="block mt-4 text-sm">
            <span className="text-ink-2">Value dimension</span>
            <select
              value={dim}
              onChange={(e) => setDim(e.target.value as DimensionKey)}
              className="mt-1 w-full rounded-md border border-line bg-page px-2 py-1.5"
            >
              {DIMENSIONS.map((d) => <option key={d.key} value={d.key}>{d.label}</option>)}
            </select>
          </label>
        )}

        <MapLegend lens={lens} dim={dim} />

        {sel ? (
          <SelectedPanel id={sel.id} dim={dim} lens={lens} onClose={() => setSelected(null)} />
        ) : (
          <p className="mt-5 text-sm text-muted">Click a building on the map to see its evidence.</p>
        )}
      </aside>

      {/* Map */}
      <div className="relative h-[60vh] lg:h-auto lg:flex-1">
        <Map
          initialViewState={{ longitude: 103.84, latitude: 1.345, zoom: 10.8 }}
          minZoom={10}
          maxZoom={18}
          maxBounds={[103.5, 1.13, 104.2, 1.53]}
          mapStyle={MAP_STYLE}
          interactiveLayerIds={['buildings']}
          onMouseMove={onMove}
          onMouseLeave={() => setHover(null)}
          onClick={(e) => setSelected(e.features?.[0]?.properties.id ?? null)}
          cursor={hover ? 'pointer' : 'grab'}
        >
          <NavigationControl position="top-right" showCompass={false} />
          <Source id="b" type="geojson" data={geojson}>
            {lens !== 'gap' && (
              <Layer
                id="heat"
                type="heatmap"
                paint={{
                  'heatmap-weight': ['interpolate', ['linear'], heatWeight, 0, 0, heatMax, 1] as never,
                  'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 10, 30, 15, 80],
                  'heatmap-intensity': 0.9,
                  'heatmap-opacity': 0.55,
                  'heatmap-color': ['interpolate', ['linear'], ['heatmap-density'],
                    0, 'rgba(57,135,229,0)', 0.2, 'rgba(134,182,239,0.5)', 0.5, '#3987e5', 0.8, '#1c5cab', 1, '#0d366b'],
                }}
              />
            )}
            <Layer
              id="buildings"
              type="circle"
              paint={{
                'circle-color': circleColor as never,
                'circle-radius': circleRadius as never,
                // Thin evidence: faded fill with a dashed-looking muted ring
                'circle-opacity': ['case', ['==', ['get', 'thin'], 1], 0.35, 0.95],
                'circle-stroke-width': 2,
                'circle-stroke-color': ['case', ['==', ['get', 'thin'], 1], '#898781', dark ? '#1a1a19' : '#fcfcfb'],
              }}
            />
          </Source>
          {hover && hb && (
            <Popup longitude={hover.lng} latitude={hover.lat} closeButton={false} offset={12} className="cg-popup">
              <HoverText id={hb.id} name={hb.name} lens={lens} dim={dim} />
            </Popup>
          )}
        </Map>
      </div>
    </div>
  )

  function HoverText({ id, name, lens, dim }: { id: string; name: string; lens: Lens; dim: DimensionKey }) {
    const s = summary.buildings[id]
    const c = s.dims[dim]
    return (
      <div className="text-xs text-[#0b0b0b] min-w-40">
        <div className="font-semibold text-sm">{name}</div>
        {lens === 'signature' && <div>{DIM_LABEL[dim]}: {pct(c.public.share)} of public comments ({c.public.total})</div>}
        {lens === 'gap' && <div>{DIM_LABEL[dim]}: public {pct(c.public.share)} · experts {pct(c.expert.share)}</div>}
        {lens === 'coverage' && <div>{s.public_total} public voices{s.thin ? ' · thin evidence' : ''}</div>}
        {lens === 'recognition' && <div>{s.award_count} award{s.award_count === 1 ? '' : 's'} · {s.public_total} public voices</div>}
      </div>
    )
  }
}

function MapLegend({ lens, dim }: { lens: Lens; dim: DimensionKey }) {
  const bar = (stops: string[]) => (
    <div className="h-2.5 rounded-sm" style={{ background: `linear-gradient(to right, ${stops.join(',')})` }} />
  )
  return (
    <div className="mt-5 text-xs text-ink-2 space-y-2">
      {lens === 'signature' && (
        <>
          <div>Dot colour: share of public comments about <strong>{DIM_LABEL[dim]}</strong></div>
          {bar(BLUE)}
          <div className="flex justify-between tabnum"><span>0%</span><span>60%+</span></div>
          <div>Glow: number of those comments</div>
        </>
      )}
      {lens === 'gap' && (
        <>
          <div>Public share minus expert share for <strong>{DIM_LABEL[dim]}</strong></div>
          {bar([DIVERGE.expert, DIVERGE.expertSoft, DIVERGE.mid, DIVERGE.publicSoft, DIVERGE.public])}
          <div className="flex justify-between"><span>Experts mention more</span><span>Public more</span></div>
        </>
      )}
      {lens === 'coverage' && (
        <>
          <div>Dot size and glow: number of public voices</div>
          {bar([BLUE[1], BLUE[4]])}
        </>
      )}
      {lens === 'recognition' && (
        <>
          <div className="flex items-center gap-2"><span className="size-3 rounded-full" style={{ background: EXPERT }} /> Awarded (size = number of awards)</div>
          <div className="flex items-center gap-2"><span className="size-3 rounded-full bg-[#b5b3ab]" /> No award on record</div>
          <div>Blue glow: where public voices concentrate</div>
        </>
      )}
      <div className="flex items-center gap-2 pt-1">
        <span className="size-3 rounded-full border-2 border-muted opacity-60" /> Faded with grey ring = thin evidence
      </div>
    </div>
  )
}

function SelectedPanel({ id, dim, lens, onClose }: { id: string; dim: DimensionKey; lens: Lens; onClose: () => void }) {
  const { byId, summary } = useData()
  const b = byId[id]
  const s = summary.buildings[id]
  const c = s.dims[dim]
  return (
    <div className="mt-5 rounded-lg border border-line p-3">
      <div className="flex justify-between gap-2">
        <div>
          <div className="font-semibold">{b.name}</div>
          <div className="text-xs text-ink-2">{b.type} · {b.planning_area}{b.year_completed ? ` · ${b.year_completed}` : ''}</div>
        </div>
        <button onClick={onClose} className="text-muted hover:text-ink text-sm" aria-label="Close">✕</button>
      </div>
      <div className="mt-3 grid grid-cols-3 gap-2 text-center">
        <div><div className="text-lg font-semibold">{s.public_total}</div><div className="text-[11px] text-ink-2">public</div></div>
        <div><div className="text-lg font-semibold">{s.expert_total}</div><div className="text-[11px] text-ink-2">expert</div></div>
        <div><div className="text-lg font-semibold">{s.award_count}</div><div className="text-[11px] text-ink-2">awards</div></div>
      </div>
      {(lens === 'signature' || lens === 'gap') && (
        <div className="mt-3 text-sm">
          <div className="text-ink-2">{DIM_LABEL[dim]}</div>
          <div className="mt-1"><StatusBadge status={c.status} thin={c.thin} /></div>
        </div>
      )}
      <Link to={`/buildings/${id}`} className="mt-3 inline-block text-sm font-medium underline underline-offset-2">
        Open building profile →
      </Link>
    </div>
  )
}
