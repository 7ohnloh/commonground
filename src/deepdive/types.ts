export interface SitePart {
  key: string
  label: string
  description: string
  label_at?: [number, number, number] // optional label position [x east, y north, height] in metres
}

// Optional material hint for hand-made models. Shapes without one use the default part tone.
export type SiteTone = 'light' | 'dark' | 'glass' | 'timber' | 'timber-dark' | 'green' | 'green-dark' | 'lawn' | 'blue' | 'red'

export interface SiteShape {
  part: string // a SitePart key, or "context" for neighbouring buildings
  height_m: number
  min_height_m: number
  height_source: 'tag' | 'levels' | 'default'
  ring: number[][] // [x east, y north] in metres from the site origin
  holes?: number[][][]
  tone?: SiteTone
  name?: string
  osm?: string
}

export interface SiteData {
  id: string
  name: string
  private: boolean
  illustrative?: boolean // hand-made stand-in model, not real building shapes
  attribution: string
  fetched: string
  view_from_deg?: number // compass bearing the camera starts at
  view_elev_deg?: number // starting camera height above the horizon, default 24
  parts: SitePart[]
  shapes: SiteShape[]
}
