import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue()],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (!id.includes('node_modules')) return
          if (id.includes('element-plus')) return 'vendor-ui'
          if (id.includes('axios')) return 'vendor-net'
          if (id.includes('/vue/')) return 'vendor-vue'
          return 'vendor'
        }
      }
    }
  }
})
