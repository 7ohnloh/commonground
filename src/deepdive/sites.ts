import type { SiteData } from './types'

// The only buildings that get a 3D section on their deep-dive page.
// Marina Bay Sands has no 3D model on its page; it uses the drawing and the explorer instead.
export const SITE_IDS = ['fortune-centre', 'touching-eden-house'] as const

// Site files written by pipeline/fetch_osm.py. Dropping <id>.json into
// src/artifact/data/sites/ is all it takes for a site to appear.
const files = import.meta.glob<{ default: SiteData }>('../artifact/data/sites/*.json')

export function siteIdFromHash(hash: string): string | null {
  const m = hash.match(/^#sentiment-([\w-]+)$/)
  return m && (SITE_IDS as readonly string[]).includes(m[1]) ? m[1] : null
}

/** Resolves to the site's data, or null when its file has not been generated yet. */
export async function loadSite(id: string): Promise<SiteData | null> {
  const load = files[`../artifact/data/sites/${id}.json`]
  return load ? (await load()).default : null
}
