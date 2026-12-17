import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Dev: /api is proxied to FastAPI on :8000 (no CORS needed). Prod: set VITE_API_URL at build time.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  base: "./",
  server: { port: 5173, proxy: { "/api": "http://localhost:8000" } },
});
