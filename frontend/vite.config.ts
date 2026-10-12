import { svelte } from '@sveltejs/vite-plugin-svelte'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [svelte()],
  server: {
    host: '0.0.0.0',
    port: 8742,
    strictPort: true,
    proxy: {
      '/api': 'http://127.0.0.1:8741',
    },
  },
  preview: {
    host: '0.0.0.0',
    port: 8742,
    strictPort: true,
  },
})
