import { Component, Suspense, lazy, useEffect, useState, type ReactNode } from 'react'
import { loadSite, siteIdFromHash } from './sites'
import type { SiteData } from './types'
import './deepdive.css'

// three.js only downloads when a 3D site page is actually opened.
const SiteViewer = lazy(() => import('./SiteViewer'))

type Loaded = { id: string; site: SiteData | null; failed?: boolean }

class Boundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    return this.state.failed ? <Notice title="The 3D view could not start" text="Your browser may not support WebGL. The rest of this page is unaffected." /> : this.props.children
  }
}

function Notice({ title, text }: { title: string; text: string }) {
  return (
    <div className="dd-empty">
      <b>{title}</b>
      <span>{text}</span>
    </div>
  )
}

/**
 * The "Explore in 3D" section of the building page. Lives in the #siteViewerMount
 * element of the ported markup and follows the URL hash on its own, so the vanilla
 * page logic needs to know nothing about it.
 */
export default function DeepDive3D({ host }: { host: HTMLElement }) {
  const [id, setId] = useState(() => siteIdFromHash(location.hash))
  const [loaded, setLoaded] = useState<Loaded | null>(null)

  useEffect(() => {
    const onHash = () => setId(siteIdFromHash(location.hash))
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  useEffect(() => {
    host.hidden = !id
    if (!id) return
    let live = true
    loadSite(id).then(
      (site) => live && setLoaded({ id, site }),
      () => live && setLoaded({ id, site: null, failed: true }),
    )
    return () => {
      live = false
    }
  }, [id, host])

  if (!id) return null
  const cur = loaded && loaded.id === id ? loaded : null
  const loading = <Notice title="Loading the 3D model" text="Building shapes from OpenStreetMap." />

  return (
    <>
      <div className="dd-hd">
        <div>
          <div className="mono">Explore in 3D</div>
          <h2>{cur?.site ? `${cur.site.name}, part by part` : 'The building, part by part'}</h2>
        </div>
        <p>Drag to orbit, scroll to zoom. Select a part to see what is said about it.</p>
      </div>
      {!cur ? (
        loading
      ) : cur.site ? (
        <Boundary key={id}>
          <Suspense fallback={loading}>
            <SiteViewer site={cur.site} />
          </Suspense>
        </Boundary>
      ) : cur.failed ? (
        <Notice title="The 3D model could not be loaded" text="Reload the page to try again." />
      ) : (
        <Notice title="3D model coming soon" text="We have not built the model for this building yet. Everything else on this page is ready to explore." />
      )}
    </>
  )
}
