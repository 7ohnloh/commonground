export interface SitePart {
  key: string
  label: string
  description: string
}

export interface SiteShape {
  part: string // a SitePart key, or "context" for neighbouring buildings
  height_m: number
  min_height_m: number
  height_source: 'tag' | 'levels' | 'default'
  ring: number[][] // [x east, y north] in metres from the site origin
  holes?: number[][][]
  name?: string
  osm?: string
}

export interface SiteData {
  id: string
  name: string
  private: boolean
  attribution: string
  fetched: string
  view_from_deg?: number
  parts: SitePart[]
  shapes: SiteShape[]
}
