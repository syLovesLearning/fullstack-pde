import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const basePath = process.env.VITE_BASE_PATH || '/pde/'

export default defineConfig({
  base: basePath,
  plugins: [vue()],
  server: {
    port: 5176,
    proxy: {
      '/pde/api': {
        target: 'http://127.0.0.1:8002',
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/pde/, ''),
      },
      '/pde/health': {
        target: 'http://127.0.0.1:8002',
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/pde/, ''),
      },
      '/api': {
        target: 'http://127.0.0.1:8002',
        changeOrigin: true,
      },
      '/health': {
        target: 'http://127.0.0.1:8002',
        changeOrigin: true,
      },
    },
  },
})
