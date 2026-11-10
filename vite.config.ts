import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // maplibre-gl loads its worker from a file next to itself; pre-bundling breaks that path
  optimizeDeps: { exclude: ['maplibre-gl'] },
})
