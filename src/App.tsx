import { NavLink, Route, Routes } from 'react-router-dom'
import { useData } from './lib/data'
import MapPage from './pages/MapPage'
import BuildingsPage from './pages/BuildingsPage'
import BuildingPage from './pages/BuildingPage'
import AwardsPage from './pages/AwardsPage'
import AboutPage from './pages/AboutPage'

const NAV = [
  { to: '/', label: 'Map' },
  { to: '/buildings', label: 'Buildings' },
  { to: '/awards', label: 'Award trends' },
  { to: '/about', label: 'About' },
]

export default function App() {
  const { summary } = useData()
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-line bg-surface">
        <div className="mx-auto max-w-7xl px-4 h-14 flex items-center gap-6">
          <NavLink to="/" className="font-semibold tracking-tight whitespace-nowrap">CommonGround</NavLink>
          <nav className="flex gap-1 overflow-x-auto text-sm">
            {NAV.map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end={n.to === '/'}
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-md whitespace-nowrap ${isActive ? 'bg-page text-ink font-medium' : 'text-ink-2 hover:text-ink'}`
                }
              >
                {n.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>
      {summary.sample && (
        <div className="bg-banner text-ink text-sm">
          <div className="mx-auto max-w-7xl px-4 py-2">
            <strong>Sample data.</strong> Quotes, counts and award records are invented so the prototype works.
            Building names and locations are real. Replace with pipeline output before sharing results.
          </div>
        </div>
      )}
      <main className="flex-1">
        <Routes>
          <Route path="/" element={<MapPage />} />
          <Route path="/buildings" element={<BuildingsPage />} />
          <Route path="/buildings/:id" element={<BuildingPage />} />
          <Route path="/awards" element={<AwardsPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="*" element={<p className="p-6">Page not found.</p>} />
        </Routes>
      </main>
    </div>
  )
}
