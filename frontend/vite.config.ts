import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
const headers = {
  "X-Frame-Options": "DENY",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
};
export default defineConfig({
  plugins: [react(), tailwind()],
  preview: { headers },
  server: { headers, host: "127.0.0.1", port: 5173, strictPort: true },
  test: { environment: "jsdom" },
});
