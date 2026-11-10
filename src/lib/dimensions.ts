import codebook from '../../pipeline/codebook.json'
import type { DimensionKey } from './types'

export interface Dimension { key: DimensionKey; label: string; definition: string; example: string }

export const DIMENSIONS = codebook.dimensions as Dimension[]
export const DIM_LABEL = Object.fromEntries(DIMENSIONS.map((d) => [d.key, d.label])) as Record<DimensionKey, string>

export const SOURCE_LABEL: Record<string, string> = {
  google: 'Google Reviews',
  tripadvisor: 'Tripadvisor',
  youtube: 'YouTube',
  sia_award: 'SIA award citation',
  pda_award: 'PDA citation',
  paper: 'Research paper',
}

export const REMOVED_LABEL: Record<string, string> = {
  too_short: 'Too short',
  spam: 'Spam',
  duplicate: 'Duplicate',
  off_topic: 'Off-topic',
  abuse: 'Abuse',
  other: 'Other',
}
