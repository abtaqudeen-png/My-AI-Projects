import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// In development the frontend calls relative /api paths and Vite proxies them
// to the FastAPI backend, so no CORS configuration is needed locally.
// For a deployed frontend, set VITE_API_BASE_URL to the backend origin
// (see .env.example) and add the frontend origin to the backend CORS_ORIGINS.
export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
  preview: {
    host: '127.0.0.1',
    port: 4173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
});
