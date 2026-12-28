import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

// workshop.py passes the ports; these defaults are for running `npm run dev` by hand.
const apiPort = process.env.API_PORT || 8000
const webPort = Number(process.env.WEB_PORT || 5173)

export default defineConfig({
  plugins: [vue()],
  server: {
    host: '127.0.0.1',
    port: webPort,
    strictPort: true,
    allowedHosts: ['.app.github.dev'],
    proxy: { '/api': { target: `http://127.0.0.1:${apiPort}`, changeOrigin: true } },
  },
  test: { environment: 'happy-dom' },
})
