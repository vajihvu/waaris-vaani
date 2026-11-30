import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],

  server: {
    // Proxy /api to the FastAPI backend in local development
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },

  build: {
    outDir: "dist",
    // Raise the warning limit slightly; we'll verify gzip size in Phase 8
    chunkSizeWarningLimit: 500,
  },
});
