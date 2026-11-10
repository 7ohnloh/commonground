// Mirrors docs/DATA_FORMAT.md. The pipeline must write files in this shape.

export type DimensionKey =
  | 'aesthetic' | 'functional' | 'place_attachment' | 'social' | 'cultural'
  | 'environmental' | 'economic' | 'wellbeing' | 'technical' | 'contextual'

export type Group = 'public' | 'expert'

export interface Building {
  id: string
  name: string
  aliases: string[]
  lat: number
  lng: number
  planning_area: string
  type: string
  year_completed: number | null
  architect: string | null
  sources: Record<string, string | null>
  sample?: boolean
}

export interface Tag {
  dimension: DimensionKey
  polarity: '+' | '-'
  evidence: string
}

export interface Mention {
  id: string
  building_id: string
  group: Group
  source: string
  source_name: string
  date: string
  text: string
  url: string | null
  award_id: string | null
  filter: { status: 'kept' | 'removed'; reason: string | null }
  usefulness: 1 | 2 | 3 | null
  tags: Tag[]
  sample?: boolean
}

export interface Award {
  id: string
  award: string
  year: number
  category: string
  building_id: string
  citation_url: string | null
  sample?: boolean
}

export interface Side { pos: number; neg: number; total: number; share: number }
export type DimStatus = 'common' | 'public_only' | 'expert_only' | 'none'

export interface DimCell { public: Side; expert: Side; status: DimStatus; thin: boolean }

export interface BuildingSummary {
  public_total: number
  expert_total: number
  removed: number
  removed_by_reason: Record<string, number>
  award_count: number
  thin: boolean
  dims: Record<DimensionKey, DimCell>
}

export interface Summary {
  generated_at: string
  sample: boolean
  thresholds: { value_public_min: number; area_public_min: number; common_public_min: number; common_expert_min: number }
  buildings: Record<string, BuildingSummary>
  areas: Record<string, { public_total: number; expert_total: number; buildings: number; awards: number; thin: boolean }>
  award_trend: ({ year: number; citations: number } & Record<DimensionKey, number>)[]
}
