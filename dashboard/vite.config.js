import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The API allows requests from port 5173 only, so fail loudly if it is taken.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true },
});
