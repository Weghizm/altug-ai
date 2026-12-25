import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react({ jsxImportSource: '@i18n' }),
    tailwindcss()
  ],
  resolve: {
    // JSX metinleri Farsça/Arapça için src/i18n-jsx üzerinden geçer.
    alias: { '@i18n': fileURLToPath(new URL('./src/i18n-jsx', import.meta.url)) }
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
