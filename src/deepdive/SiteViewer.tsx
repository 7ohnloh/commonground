import { useEffect, useMemo, useRef, useState, type CSSProperties, type RefObject } from 'react'
import { Canvas, useFrame, type ThreeEvent } from '@react-three/fiber'
import { Edges, Html, OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import type { SiteData, SitePart, SiteShape, SiteTone } from './types'

// Neutral, paper-toned materials so the model sits inside the page's palette.
const C = {
  ground: '#EFECE6',
  context: '#ECE9E3',
  contextEdge: '#DAD6CD',
  part: '#CFCAC0',
  partEdge: '#55524C',
  hover: '#A19B8F',
  selected: '#141414',
  selectedEdge: '#F4F2EE',
}

// Muted tones a hand-made model can ask for per shape (SiteShape.tone).
const TONES: Record<SiteTone, string> = {
  light: '#E6E2D9',
  dark: '#8F8A80',
  glass: '#A9B0B1',
  timber: '#BFA588',
  'timber-dark': '#7A6553',
  green: '#B1BAA4',
  'green-dark': '#99A48E',
  lawn: '#D5D8C6',
  blue: '#5F79A8',
  red: '#B96F60',
}

const FOV = 32
const ELEVATION = 24 // default degrees above the horizon the camera starts at

interface Solid {
  part: string
  geometry: THREE.ExtrudeGeometry
  base: number
  top: number
  tone?: SiteTone
  at: [number, number] // footprint centre on the ground plane (x, z)
  reach: number // footprint radius
}

interface Model {
  solids: Solid[]
  anchors: Record<string, [number, number, number]> // label position per part
  centre: [number, number, number]
  radius: number
  distance: number // starting camera distance
  top: number // height of the site's tallest own part
}

function ringArea(r: number[][]) {
  let a = 0
  for (let i = 0; i < r.length; i++) {
    const [x0, y0] = r[i]
    const [x1, y1] = r[(i + 1) % r.length]
    a += x0 * y1 - x1 * y0
  }
  return Math.abs(a / 2)
}

function ringCentre(r: number[][]): [number, number] {
  const n = r.length || 1
  return [r.reduce((s, p) => s + p[0], 0) / n, r.reduce((s, p) => s + p[1], 0) / n]
}

function extrude(s: SiteShape) {
  const shape = new THREE.Shape(s.ring.map(([x, y]) => new THREE.Vector2(x, y)))
  for (const h of s.holes ?? []) shape.holes.push(new THREE.Path(h.map(([x, y]) => new THREE.Vector2(x, y))))
  const depth = Math.max(s.height_m - s.min_height_m, 0.5)
  const g = new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: false })
  g.rotateX(-Math.PI / 2) // footprint (x east, y north) -> ground plane, height -> up
  return g
}

function buildModel(site: SiteData): Model {
  const solids = site.shapes.map((s): Solid => {
    const [cx, cy] = ringCentre(s.ring)
    const reach = Math.max(...s.ring.map(([x, y]) => Math.hypot(x - cx, y - cy)))
    return { part: s.part, geometry: extrude(s), base: s.min_height_m, top: s.height_m, tone: s.tone, at: [cx, -cy], reach }
  })

  // Frame the camera on the site's own parts, not the neighbours.
  const own = site.shapes.filter((s) => s.part !== 'context')
  const framed = own.length ? own : site.shapes
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity, top = 0
  for (const s of framed) {
    for (const [x, y] of s.ring) {
      minX = Math.min(minX, x); maxX = Math.max(maxX, x)
      minY = Math.min(minY, y); maxY = Math.max(maxY, y)
    }
    top = Math.max(top, s.height_m)
  }
  const radius = Math.max(Math.hypot(maxX - minX, maxY - minY, top) / 2, 20)

  // Each label floats above its part's tallest shape (largest footprint breaks ties).
  const anchors: Model['anchors'] = {}
  for (const p of site.parts) {
    const shapes = site.shapes.filter((s) => s.part === p.key)
    if (!shapes.length) continue
    if (p.label_at) {
      anchors[p.key] = [p.label_at[0], p.label_at[2], -p.label_at[1]]
      continue
    }
    const best = shapes.reduce((a, b) => (b.height_m > a.height_m || (b.height_m === a.height_m && ringArea(b.ring) > ringArea(a.ring)) ? b : a))
    const [cx, cy] = ringCentre(best.ring)
    // Tower-like parts carry their label on the shaft, so it does not collide with
    // whatever sits on the roof; everything else gets it just above the top.
    const rise = best.height_m - best.min_height_m
    const slender = rise > 2 * Math.sqrt(ringArea(best.ring))
    anchors[p.key] = [cx, slender ? best.min_height_m + rise * 0.6 : best.height_m + radius * 0.035, -cy]
  }

  // Far enough back that a tall, narrow site still fits the stage's height.
  const el = THREE.MathUtils.degToRad(site.view_elev_deg ?? ELEVATION)
  const seen = top * Math.cos(el) + Math.hypot(maxX - minX, maxY - minY) * Math.sin(el)
  const fit = (seen / 2 / Math.tan(THREE.MathUtils.degToRad(FOV / 2))) * 1.03
  const distance = Math.max(radius * 2.3, fit)

  return { solids, anchors, centre: [(minX + maxX) / 2, top * 0.4, -(minY + maxY) / 2], radius, distance, top }
}

// A neighbouring building. It is kept pale, and ghosts out while it stands between
// the camera and the site so the subject is never hidden behind a taller neighbour.
function ContextSolid({ solid, centre, radius, top }: { solid: Solid; centre: [number, number, number]; radius: number; top: number }) {
  const mesh = useRef<THREE.Mesh>(null)
  const opacity = useRef(1)
  useFrame(({ camera }, dt) => {
    const m = mesh.current
    if (!m) return
    const vx = camera.position.x - centre[0]
    const vz = camera.position.z - centre[2]
    const dist = Math.hypot(vx, vz) || 1
    const ux = vx / dist, uz = vz / dist
    const rx = solid.at[0] - centre[0], rz = solid.at[1] - centre[2]
    const along = rx * ux + rz * uz // how far towards the camera the neighbour stands
    const aside = Math.abs(rx * uz - rz * ux)
    const sightline = (camera.position.y * Math.max(along - solid.reach, 0)) / dist
    // low neighbours never hide much, so only ones of some height relative to the site ghost out
    const blocks = along > 0 && aside < radius * 2.5 + solid.reach && solid.top > sightline * 0.85 && solid.top > top * 0.25
    const goal = blocks ? 0.07 : 1
    if (Math.abs(goal - opacity.current) < 0.002 && opacity.current === goal) return
    const next = THREE.MathUtils.damp(opacity.current, goal, 10, dt)
    opacity.current = Math.abs(goal - next) < 0.005 ? goal : next
    m.traverse((o) => {
      const mat = (o as THREE.Mesh).material as THREE.Material | undefined
      if (!mat) return
      mat.transparent = opacity.current < 1
      mat.opacity = opacity.current
      mat.depthWrite = opacity.current > 0.5
    })
  })
  return (
    <mesh ref={mesh} geometry={solid.geometry} position-y={solid.base}>
      <meshStandardMaterial color={C.context} roughness={1} />
      <Edges threshold={20} color={C.contextEdge} />
    </mesh>
  )
}

function hoverTone(tone?: SiteTone) {
  return tone ? '#' + new THREE.Color(TONES[tone]).multiplyScalar(0.78).getHexString() : C.hover
}

function Scene({ site, model, labelLayer, hovered, selected, onHover, onSelect }: {
  site: SiteData
  labelLayer: RefObject<HTMLDivElement | null>
  model: Model
  hovered: string | null
  selected: string | null
  onHover: (k: string | null) => void
  onSelect: (k: string | null) => void
}) {
  const { centre, radius, distance } = model
  const camera = useMemo(() => {
    const az = THREE.MathUtils.degToRad(site.view_from_deg ?? 200) // compass bearing the viewer stands at
    const el = THREE.MathUtils.degToRad(site.view_elev_deg ?? ELEVATION)
    const d = distance
    return [
      centre[0] + d * Math.cos(el) * Math.sin(az),
      centre[1] + d * Math.sin(el),
      centre[2] - d * Math.cos(el) * Math.cos(az),
    ] as [number, number, number]
  }, [site, centre, distance])

  const over = (k: string) => (e: ThreeEvent<PointerEvent>) => {
    e.stopPropagation()
    onHover(k)
  }
  const click = (k: string) => (e: ThreeEvent<MouseEvent>) => {
    e.stopPropagation()
    if (e.delta < 5) onSelect(k) // ignore the click that ends an orbit drag
  }

  return (
    <Canvas
      flat
      dpr={[1, 2]}
      camera={{ position: camera, fov: FOV, near: 1, far: radius * 40 }}
      onPointerMissed={() => onSelect(null)}
    >
      <ambientLight intensity={1.5} />
      <directionalLight position={[radius, radius * 2.5, radius * 1.2]} intensity={1.6} />
      <directionalLight position={[-radius * 2, radius, -radius]} intensity={0.5} />

      <mesh rotation-x={-Math.PI / 2} position={[centre[0], -0.3, centre[2]]}>
        <circleGeometry args={[radius * 1.3, 96]} />
        <meshBasicMaterial color={C.ground} />
      </mesh>

      {model.solids.map((s, i) => {
        if (s.part === 'context') return <ContextSolid key={i} solid={s} centre={centre} radius={radius} top={model.top} />
        const sel = selected === s.part
        const hov = hovered === s.part
        return (
          <mesh key={i} geometry={s.geometry} position-y={s.base}
            onPointerOver={over(s.part)} onPointerOut={() => onHover(null)} onClick={click(s.part)}>
            <meshStandardMaterial color={sel ? C.selected : hov ? hoverTone(s.tone) : s.tone ? TONES[s.tone] : C.part} roughness={0.9} />
            <Edges threshold={20} color={sel ? C.selectedEdge : C.partEdge} />
          </mesh>
        )
      })}

      {site.parts.map((p) => model.anchors[p.key] && (
        <Html key={p.key} position={model.anchors[p.key]} center zIndexRange={[2, 0]} portal={labelLayer as RefObject<HTMLElement>}>
          <button type="button"
            className={'dd-label' + (selected === p.key ? ' is-sel' : hovered === p.key ? ' is-hov' : '')}
            onClick={() => onSelect(p.key)}
            onPointerEnter={() => onHover(p.key)} onPointerLeave={() => onHover(null)}>
            {p.label}
          </button>
        </Html>
      ))}

      <OrbitControls makeDefault target={centre} enablePan={false}
        minDistance={radius * 0.8} maxDistance={Math.max(radius * 6, distance * 2)} maxPolarAngle={Math.PI / 2 - 0.04} />
    </Canvas>
  )
}

// Tagged comments per site, from the case-study sheets. Only MBS has one so far
// (src/artifact/data/mbs-case-study/, written by pipeline/mbs_export_sheet.py).
// A tag belongs to a part when the part's key is in the tag's `parts` field.
interface Tag { comment_id: string; side: string; feature: string; parts: string[]; values: Record<string, string>; quote: string }
interface Voices { tags: Tag[]; source: Record<string, string>; exported: string }
const VOICES: Record<string, () => Promise<Voices>> = {
  mbs: () =>
    Promise.all([
      import('../artifact/data/mbs-case-study/tags.json'),
      import('../artifact/data/mbs-case-study/comments.json'),
      import('../artifact/data/mbs-case-study/meta.json'),
    ]).then(([t, c, m]) => ({
      tags: t.default as unknown as Tag[],
      // Source name only, without the bracketed detail (which can name a person).
      source: Object.fromEntries((c.default as { id: string; source: string }[]).map((x) => [x.id, String(x.source ?? '').replace(/\s*\(.*$/, '')])),
      exported: m.default.exported,
    })),
}
const cache: Record<string, Promise<Voices>> = {}

function PartVoices({ siteId, part }: { siteId: string; part: string }) {
  const [data, setData] = useState<Voices | null>(null)
  const [failed, setFailed] = useState(false)
  const [all, setAll] = useState<Record<string, boolean>>({})
  useEffect(() => {
    let live = true
    cache[siteId] ??= VOICES[siteId]()
    cache[siteId].then((v) => live && setData(v), () => live && setFailed(true))
    return () => {
      live = false
    }
  }, [siteId])

  if (failed) return <div className="dd-slot"><div className="k">Public vs expert for this part</div><p>The comments could not be loaded.</p></div>
  if (!data) return <div className="dd-slot"><div className="k">Public vs expert for this part</div><p>Loading comments…</p></div>

  const tags = data.tags.filter((t) => t.parts.includes(part))
  const sides = [
    { key: 'Public', label: 'Public', unit: ['comment', 'comments'], c: 'var(--pub, var(--ora))' },
    { key: 'Expert', label: 'Expert', unit: ['text', 'texts'], c: 'var(--exp, var(--blue))' },
  ].map((s) => {
    const own = tags.filter((t) => t.side === s.key)
    const seen = new Set<string>()
    const quotes = own.filter((t) => t.quote && !seen.has(t.comment_id) && seen.add(t.comment_id))
    const count: Record<string, number> = {}
    for (const t of own) for (const v of Object.keys(t.values)) count[v] = (count[v] ?? 0) + 1
    const top = Object.entries(count).sort((a, b) => b[1] - a[1]).slice(0, 2).map(([v]) => v)
    return { ...s, n: new Set(own.map((t) => t.comment_id)).size, quotes, top }
  })
  const max = Math.max(1, ...sides.map((s) => s.n))

  return (
    <div className="dd-slot dd-voices">
      <div className="k">Public vs expert for this part</div>
      <div className="dd-vbars">
        {sides.map((s) => (
          <div key={s.key} className="dd-vbar" style={{ '--c': s.c } as CSSProperties}>
            <span>{s.label}</span>
            <i><b style={{ width: `${(s.n / max) * 100}%` }} /></i>
            <em>{s.n} {s.unit[s.n === 1 ? 0 : 1]}</em>
          </div>
        ))}
      </div>
      {sides.map((s) => {
        const open = all[s.key]
        const shown = open ? s.quotes : s.quotes.slice(0, 2)
        return (
          <div key={s.key} className="dd-vside" style={{ '--c': s.c } as CSSProperties}>
            <div className="h">{s.label}{s.top.length > 0 && <span> · mostly {s.top.join(', ')}</span>}</div>
            {shown.length ? (
              <ul>
                {shown.map((t) => (
                  <li key={t.comment_id + t.feature}>“{t.quote}”<span>{data.source[t.comment_id]}{t.feature ? ` · ${t.feature}` : ''}</span></li>
                ))}
              </ul>
            ) : (
              <p>No {s.label.toLowerCase()} {s.unit[1]} tagged to this part yet.</p>
            )}
            {s.quotes.length > 2 && (
              <button type="button" className="dd-more" onClick={() => setAll({ ...all, [s.key]: !open })}>
                {open ? 'Show fewer' : `Show all ${s.quotes.length}`}
              </button>
            )}
          </div>
        )
      })}
      <p className="dd-vnote">From the case-study sheet (exported {data.exported}). Comments are matched to this part by their tagged feature.</p>
    </div>
  )
}

function Panel({ site, part, onSelect }:{ site: SiteData; part: SitePart | null; onSelect: (k: string | null) => void }) {
  const present = new Set(site.shapes.map((s) => s.part))
  // MBS: no list of parts; pick them in the model instead.
  const noList = !!VOICES[site.id]
  return (
    <aside className="dd-panel" aria-live="polite">
      <div className="k">{part ? 'Selected part' : noList ? 'Select a part' : 'Parts of this site'}</div>
      {part ? (
        <>
          <h3>{part.label}</h3>
          <p className="desc">{part.description}</p>
          {VOICES[site.id] ? (
            <PartVoices key={part.key} siteId={site.id} part={part.key} />
          ) : (
          <div className="dd-slot">
            <div className="k">Public vs expert for this part</div>
            <div className="bars" aria-hidden="true">
              <i style={{ background: 'var(--ora)' }} />
              <i style={{ background: 'var(--blue)' }} />
            </div>
            <p>Real tagged comments will appear here: what the public and what experts say about this part, side by side.</p>
          </div>
          )}
          <button type="button" className="dd-back" onClick={() => onSelect(null)}>{noList ? '← Clear selection' : '← All parts'}</button>
        </>
      ) : (
        <>
          <p className="desc">{noList ? 'Pick a part in the model to see what is said about it.' : 'Pick a part in the model or from this list to see what is said about it.'}</p>
          {!noList && <ul className="dd-parts">
            {site.parts.filter((p) => present.has(p.key)).map((p) => (
              <li key={p.key}><button type="button" onClick={() => onSelect(p.key)}>{p.label}<span aria-hidden="true">→</span></button></li>
            ))}
          </ul>}
        </>
      )}
    </aside>
  )
}

export default function SiteViewer({ site }: { site: SiteData }) {
  const model = useMemo(() => buildModel(site), [site])
  const [hovered, setHovered] = useState<string | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  // Labels are portalled here. A fixed target keeps drei's <Html> from tearing down
  // and re-creating its React roots when the canvas finishes connecting.
  const labelLayer = useRef<HTMLDivElement>(null)

  useEffect(() => () => model.solids.forEach((s) => s.geometry.dispose()), [model])

  const part = site.parts.find((p) => p.key === selected) ?? null

  return (
    <div className="dd-body">
      <div className="dd-stage" style={{ cursor: hovered ? 'pointer' : 'grab' }}>
        <Scene site={site} model={model} labelLayer={labelLayer} hovered={hovered} selected={selected} onHover={setHovered} onSelect={setSelected} />
        <div className="dd-labels" ref={labelLayer} />
        <div className="dd-credit">
          {site.illustrative ? (
            <span>{site.attribution}</span>
          ) : (
            <>
              {site.private && <span>Location approximate · </span>}
              Building shapes <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>
              {/hand/i.test(site.attribution) && <span> · massing detail modelled by hand from photos</span>}
            </>
          )}
        </div>
      </div>
      <Panel site={site} part={part} onSelect={setSelected} />
    </div>
  )
}
