import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/cancer': 'http://localhost:8000',
      '/indicators': 'http://localhost:8000',
    },
  },
})
