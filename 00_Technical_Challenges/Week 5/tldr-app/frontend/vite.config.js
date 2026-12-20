import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  envDir: "..", // read .env from the repo root
  server: { proxy: { "/api": "http://localhost:8000" } },
});
