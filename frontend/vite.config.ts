import { fileURLToPath, URL } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    headers: { "Access-Control-Allow-Origin": "*" },
  },
  preview: {
    headers: { "Access-Control-Allow-Origin": "*" },
  },
  build: {
    rollupOptions: {
      input: {
        app: fileURLToPath(new URL("./index.html", import.meta.url)),
        reactPreview: fileURLToPath(new URL("./react-preview.html", import.meta.url)),
      },
    },
  },
});
