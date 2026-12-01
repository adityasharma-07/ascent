import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development the browser talks to Vite, which proxies /api to FastAPI, so
// cookies and requests share one origin and no CORS setup is needed locally.
export default defineConfig({
  plugins: [react()],
  envDir: "..",
  // Without this Vite walks up the tree and picks up any postcss.config.js it finds.
  css: { postcss: {} },
  server: {
    port: 5173,
    host: true, // reachable from a phone on the same Wi-Fi
    proxy: { "/api": "http://localhost:8000", "/mcp": "http://localhost:8000" },
  },
});
