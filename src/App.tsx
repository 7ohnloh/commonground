import { useEffect, useRef } from 'react'
import markup from './artifact/markup.html?raw'
import { initArtifact } from './artifact/app.js'

// Renders the artifact's page and starts its logic once.
export default function App() {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (ref.current && !ref.current.hasChildNodes()) ref.current.innerHTML = markup
    initArtifact()
  }, [])
  return <div ref={ref} />
}
