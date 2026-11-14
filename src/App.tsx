import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import markup from './artifact/markup.html?raw'
import { initArtifact } from './artifact/app.js'
import DeepDive3D from './deepdive/DeepDive3D'

// Renders the artifact's page and starts its logic once. The 3D deep-dive
// section is a React island portalled into a container inside that markup.
export default function App() {
  const ref = useRef<HTMLDivElement>(null)
  const [ddHost, setDdHost] = useState<HTMLElement | null>(null)
  useEffect(() => {
    if (ref.current && !ref.current.hasChildNodes()) ref.current.innerHTML = markup
    initArtifact()
    setDdHost(document.getElementById('siteViewerMount'))
  }, [])
  return (
    <>
      <div ref={ref} />
      {ddHost && createPortal(<DeepDive3D host={ddHost} />, ddHost)}
    </>
  )
}
