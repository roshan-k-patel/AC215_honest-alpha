import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// The app is built into the API's static folder and served at /static/app/, on the same origin as the API.
// In development (npm run dev) the API paths are proxied to the local API on port 8000.
const API_PATHS = ['/health', '/capabilities', '/benchmark', '/datasets', '/log', '/runs', '/evaluation', '/ask', '/static/logo.svg']

export default defineConfig({
  base: '/static/app/',
  plugins: [react(), tailwindcss()],
  build: { outDir: '../src/api/api/static/app', emptyOutDir: true, chunkSizeWarningLimit: 900 },
  server: { proxy: Object.fromEntries(API_PATHS.map((p) => [p, 'http://127.0.0.1:8000'])) },
})
